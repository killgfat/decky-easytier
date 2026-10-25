"""deck-easytier: 通用小工具（脱敏、转义、子进程调用）。"""
from __future__ import annotations

import json
import os
import re
import subprocess
from typing import Any, Optional, Sequence

# 常见 secret 形态：network_secret = "xxx" / network_secret: xxx
_SECRET_LINE_RE = re.compile(r'(network_secret\s*[=:]\s*)("?)([^"\r\n]*)(\2)', re.IGNORECASE)
# 命令行形式的 --network-secret xxx
_SECRET_ARG_RE = re.compile(r'(--network-secret[= ]+)(\S+)', re.IGNORECASE)


def toml_str(value: str) -> str:
    """把 Python 字符串渲染成 TOML basic string（JSON 转义与其兼容）。"""
    return json.dumps(str(value), ensure_ascii=False)


def read_secret_from_toml(text: str) -> str:
    """从 profile toml 中读取 network_secret（不存在则空串）。"""
    try:
        import tomllib  # Python 3.11+

        data = tomllib.loads(text)
        ident = data.get("network_identity") or {}
        secret = ident.get("network_secret")
        return secret if isinstance(secret, str) else ""
    except Exception:
        pass
    match = re.search(r'^\s*network_secret\s*=\s*"(.*)"\s*$', text, re.MULTILINE)
    if not match:
        return ""
    try:
        return json.loads('"' + match.group(1) + '"')
    except Exception:
        return match.group(1)


def mask_text(text: str, secrets: Sequence[str]) -> str:
    """对日志/展示文本脱敏：抹掉已知 secret 值与 network_secret 字面量。"""
    if not text:
        return ""
    out = text
    # 先按值抹除（长的优先，避免子串互相干扰）
    for secret in sorted({s for s in secrets if s}, key=len, reverse=True):
        if len(secret) >= 3:
            out = out.replace(secret, "***")
    # 再兜底抹除形如 network_secret = "..." 的字面量
    out = _SECRET_LINE_RE.sub(lambda m: m.group(1) + m.group(2) + "***" + m.group(4), out)
    out = _SECRET_ARG_RE.sub(lambda m: m.group(1) + "***", out)
    return out


def run_cmd(cmd: Sequence[str], timeout: float = 6.0, cwd: str = None) -> tuple[int, str, str]:
    """同步执行命令，返回 (returncode, stdout, stderr)。异常时 returncode=-1。

    cwd 一定要传 runtime 目录：easytier 崩溃时会在当前目录写 easytier-panic.log，
    不能让它落到插件目录（商店更新会清空）或任意 cwd。
    """
    try:
        proc = subprocess.run(
            list(cmd),
            capture_output=True,
            text=True,
            timeout=timeout,
            env=child_env(),
            cwd=cwd,
        )
        return proc.returncode, proc.stdout or "", proc.stderr or ""
    except subprocess.TimeoutExpired:
        return -1, "", "timeout after %.1fs" % timeout
    except Exception as exc:  # noqa: BLE001
        return -1, "", str(exc)


def child_env() -> dict:
    """给子进程用的环境：保留 PATH，去掉可能的代理干扰。"""
    env = dict(os.environ)
    env.pop("ET_CONFIG_FILE", None)
    env.pop("ET_CONFIG_SERVER", None)
    env.pop("ET_NETWORK_SECRET", None)
    env.setdefault("PATH", "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin")
    return env


def parse_json(text: str) -> Optional[Any]:
    text = (text or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        return None


def split_lines(value: Any) -> list[str]:
    """把 textarea 的多行输入切成列表（去空行、去注释行）。"""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        items = [str(v) for v in value]
    else:
        items = str(value).replace(",", "\n").splitlines()
    out = []
    for item in items:
        item = item.strip()
        if not item or item.startswith("#"):
            continue
        out.append(item)
    return out


def as_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return bool(value)
    return str(value).strip().lower() in ("1", "true", "yes", "on", "是", "开启")


def as_opt_int(value: Any) -> Optional[int]:
    if value is None or value == "":
        return None
    try:
        num = int(str(value).strip())
    except Exception:
        return None
    return num if num > 0 else None


def norm_peer_uri(uri: str) -> str:
    """补全用户手写的对等节点地址：host:port -> tcp://host:port。"""
    url = uri.strip()
    if not url:
        return ""
    if "://" in url:
        return url
    return "tcp://" + url


def resolve_bin_dir(plugin_dir: str, runtime_dir: str, settings_dir: str = "") -> str:
    """返回一个可写的 bin 目录。

    Decky 安装的插件目录可能属于 root，deck 用户写入会得到
    PermissionError(13)。因此：插件目录里已有可执行二进制时直接复用
    （兼容旧安装），否则依次尝试 RUNTIME / SETTINGS / ~/.local/share。
    """
    legacy = os.path.join(plugin_dir, "bin")
    for name in ("easytier-core", "easytier-cli"):
        path = os.path.join(legacy, name)
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return legacy
    roots = [
        runtime_dir,
        settings_dir,
        os.path.join(os.path.expanduser("~"), ".local", "share", "deck-easytier"),
    ]
    for root_dir in roots:
        if not root_dir:
            continue
        candidate = os.path.join(root_dir, "bin")
        try:
            os.makedirs(candidate, exist_ok=True)
            probe = os.path.join(candidate, ".write-probe")
            with open(probe, "w", encoding="utf-8") as handle:
                handle.write("ok")
            os.remove(probe)
            return candidate
        except OSError:
            continue
    return os.path.join(runtime_dir or os.path.expanduser("~"), "bin")
