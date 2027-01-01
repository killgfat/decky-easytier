"""deck-easytier: Profile 存储层。

设计要点（与 SPEC + 补充对齐指令一致）：
* profile 索引与全局设置（autostart / watchdog 等）走 Decky SettingsManager，
  落在 DECKY_PLUGIN_SETTINGS_DIR/settings.json，与插件目录生命周期解耦；
* profile 的 toml 本体落在 DECKY_PLUGIN_RUNTIME_DIR/profiles/<id>.toml；
* network_secret 只允许出现在 toml 文件里，索引/返回值一律只暴露 has_secret；
* 任何用户可编辑内容都不写入 DECKY_PLUGIN_DIR（商店更新会 rm -rf 插件目录）。
"""
from __future__ import annotations

import json
import ipaddress
import os
import re
import uuid
from typing import Any, Optional

import decky

import decket_util as util

PROFILES_KEY = "profiles"
AUTOSTART_KEY = "autostart_profile_id"
WATCHDOG_KEY = "watchdog_enabled"

DEFAULT_PROFILE = {
    "name": "新配置",
    "network_name": "",
    "hostname": "",
    "ipv4": "",
    "dhcp": False,
    "location": "",
    "disable_p2p": False,
    "enable_exit_node": False,
    "socks5_port": "",
    "mtu": "",
    "advanced": "",
    "options": {},
}


class _FallbackSettingsManager:
    """decky-loader 之外（本地冒烟/离线调试）时的等价实现。

    与 decky_loader.settings.SettingsManager 保持同样的 API：
    getSetting / setSetting / commit / read，文件为 <dir>/<name>.json。
    """

    def __init__(self, name: str, settings_directory: Optional[str] = None) -> None:
        directory = settings_directory or decky.DECKY_PLUGIN_SETTINGS_DIR
        os.makedirs(directory, exist_ok=True)
        self.path = os.path.join(directory, name + ".json")
        self.settings: dict = {}
        if os.path.exists(self.path):
            self.read()
        else:
            with open(self.path, "w", encoding="utf-8") as handle:
                handle.write("{}\n")

    def read(self) -> None:
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                self.settings = json.load(handle) or {}
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: 读取 settings.json 失败: %s", exc)
            self.settings = {}

    def commit(self) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(self.settings, handle, indent=2, ensure_ascii=False)
        os.replace(tmp, self.path)

    def getSetting(self, key: str, default: Any = None) -> Any:
        return self.settings.get(key, default)

    def setSetting(self, key: str, value: Any) -> Any:
        self.settings[key] = value
        self.commit()
        return value


def make_settings() -> Any:
    """优先用 decky-loader 注入的 settings 模块，其次用本地等价实现。"""
    try:
        import settings as decky_settings  # type: ignore  # decky-loader 注入

        return decky_settings.SettingsManager(
            name="settings", settings_directory=decky.DECKY_PLUGIN_SETTINGS_DIR
        )
    except Exception as exc:  # noqa: BLE001
        decky.logger.warning("decket: SettingsManager 不可用(%s)，回退到本地实现", exc)
        return _FallbackSettingsManager(
            name="settings", settings_directory=decky.DECKY_PLUGIN_SETTINGS_DIR
        )


def _slug(value: str, fallback: str = "decket") -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", (value or "").strip()).strip("-")
    return slug[:40] or fallback


# 官方 easytier v2.7.2 的字段清单（用于把 advanced 片段放到正确的位置）：
# * 顶层来自 easytier-core/src/config/toml.rs 的 struct Config
# * [flags] 来自 easytier-proto/proto/common.proto 的 message Flags
CONFIG_TOP_LEVEL_KEYS = {
    "netns", "hostname", "instance_name", "instance_id", "ipv4", "ipv6",
    "ipv6_public_addr_provider", "ipv6_public_addr_auto", "ipv6_public_addr_prefix",
    "dhcp", "network_identity", "listeners", "mapped_listeners", "exit_nodes",
    "peer", "proxy_network", "vpn_portal_config", "routes", "socks5_proxy",
    "port_forward", "secure_mode", "flags", "acl", "tcp_whitelist", "udp_whitelist",
    "stun_servers", "stun_servers_v6", "tcp_stun_servers", "credential_file", "source",
    "dns", "dhcpv6", "managed_credentials",
}
FLAGS_IN_CONFIG_KEYS = {
    "default_protocol", "dev_name", "enable_encryption", "enable_ipv6", "mtu",
    "latency_first", "enable_exit_node", "no_tun", "use_smoltcp",
    "relay_network_whitelist", "disable_p2p", "relay_all_peer_rpc",
    "disable_udp_hole_punching", "multi_thread", "data_compress_algo",
    "bind_device", "enable_kcp_proxy", "disable_kcp_input", "disable_relay_kcp",
    "proxy_forward_by_system", "accept_dns", "private_mode", "enable_quic_proxy",
    "disable_quic_input", "disable_relay_quic", "quic_listen_port",
    "foreign_relay_bps_limit", "multi_thread_count",
    "enable_relay_foreign_network_kcp", "enable_relay_foreign_network_quic",
    "encryption_algorithm", "disable_sym_hole_punching", "tld_dns_zone",
    "p2p_only", "disable_tcp_hole_punching", "lazy_p2p", "need_p2p",
    "instance_recv_bps_limit", "disable_upnp", "disable_relay_data",
    "enable_udp_broadcast_relay", "socket_mark", "prefer_peer_relay",
    "enable_udp_fec", "enable_udp_fec_kcp", "enable_udp_fec_quic",
}

OPTION_LIST_FIELDS = {
    "listener_urls": "listeners",
    "exit_nodes": "exit_nodes",
    "routes": "routes",
    "mapped_listeners": "mapped_listeners",
}
OPTION_FLAG_BOOL_KEYS = (
    "disable_p2p",
    "p2p_only",
    "enable_exit_node",
    "latency_first",
    "multi_thread",
    "no_tun",
    "private_mode",
    "relay_all_peer_rpc",
    "disable_upnp",
    "use_smoltcp",
    "enable_kcp_proxy",
    "enable_quic_proxy",
    "enable_udp_broadcast_relay",
    "prefer_peer_relay",
    "enable_udp_fec",
    "enable_udp_fec_kcp",
    "enable_udp_fec_quic",
)
OPTION_FLAG_INT_KEYS = ("instance_recv_bps_limit", "multi_thread_count")
OPTION_FLAG_STR_KEYS = ("dev_name",)


def _split_values(value) -> list:
    """把列表/逗号/换行分隔的输入统一成去重列表。"""
    if isinstance(value, (list, tuple)):
        items = value
    else:
        items = re.split(r"[\n,，;；]+", str(value or ""))
    seen = set()
    result = []
    for item in items:
        text = str(item).strip()
        if text and text not in seen:
            seen.add(text)
            result.append(text)
    return result


def _clean_options(raw, previous=None) -> dict:
    """只保留白名单字段，并把类型收敛（bool/int/str/list）。"""
    prev = previous if isinstance(previous, dict) else {}
    raw = raw if isinstance(raw, dict) else {}
    flags_in = raw.get("flags", prev.get("flags") or {})
    flags = {key: bool(flags_in.get(key)) for key in OPTION_FLAG_BOOL_KEYS}
    result = {"flags": flags}
    for key in OPTION_FLAG_INT_KEYS:
        value = raw.get(key, prev.get(key, ""))
        try:
            number = int(str(value).strip() or 0)
        except (TypeError, ValueError):
            number = 0
        result[key] = number if number > 0 else ""
    for key in OPTION_FLAG_STR_KEYS:
        result[key] = str(raw.get(key, prev.get(key, "")) or "").strip()
    for key in ("relay_network_whitelist", "proxy_cidrs") + tuple(OPTION_LIST_FIELDS):
        result[key] = _split_values(raw.get(key, prev.get(key, "")))
    return result


_KEY_LINE_RE = re.compile(r"^\s*([A-Za-z0-9_-]+)\s*=")
_TABLE_HEADER_RE = re.compile(r"^\s*\[")


_FLAGS_HEADER_RE = re.compile(r"^\s*\[flags\]\s*(?:#.*)?$")
_ANY_TABLE_RE = re.compile(r"^\s*\[")


def _merge_flags_table(adv_lines, wanted):
    """把 UI 开关（wanted: [(key, line)]）并入 advanced 片段里的 [flags] 表。

    advanced 里没有 [flags] 表时追加一个；已有该表时按 key 去重后插入，
    避免「用户写了 [flags] 表 → 表单勾选项被整段忽略」。
    """
    lines = list(adv_lines)
    added = []
    header = None
    for index, line in enumerate(lines):
        if _FLAGS_HEADER_RE.match(line):
            header = index
            break

    if header is None:
        if wanted:
            lines.extend(["", "[flags]"])
            lines.extend(line for _key, line in wanted)
            added = [key for key, _line in wanted]
        return lines, added

    end = len(lines)
    for index in range(header + 1, len(lines)):
        if _ANY_TABLE_RE.match(lines[index]):
            end = index
            break

    existing = set()
    for line in lines[header + 1:end]:
        match = re.match(r"^\s*([A-Za-z0-9_-]+)\s*=", line)
        if match:
            existing.add(match.group(1))

    insert = [line for key, line in wanted if key not in existing]
    added = [key for key, _line in wanted if key not in existing]
    if insert:
        lines[header + 1:header + 1] = insert
    return lines, added


class ProfileStore:
    def __init__(self, settings_manager: Any, profiles_dir: str) -> None:
        self._settings = settings_manager
        self.profiles_dir = profiles_dir
        # 由 main.py 注入：用官方 easytier-core --check-config 校验渲染结果
        self.validator = None
        os.makedirs(self.profiles_dir, exist_ok=True)

    # ------------------------------------------------------------------ 索引
    def _raw_profiles(self) -> list[dict]:
        data = self._settings.getSetting(PROFILES_KEY, [])
        if not isinstance(data, list):
            return []
        return [dict(item) for item in data if isinstance(item, dict) and item.get("id")]

    def _write_profiles(self, profiles: list[dict]) -> None:
        self._settings.setSetting(PROFILES_KEY, profiles)

    def toml_path(self, profile_id: str) -> str:
        return os.path.join(self.profiles_dir, "%s.toml" % _slug(profile_id, "profile"))

    # ------------------------------------------------------------------ 读取
    def list_profiles(self) -> list[dict]:
        profiles = []
        for meta in self._raw_profiles():
            profiles.append(self._decorate(meta))
        profiles.sort(key=lambda p: (p.get("name") or "").lower())
        return profiles

    def get_profile(self, profile_id: str) -> Optional[dict]:
        for meta in self._raw_profiles():
            if meta.get("id") == profile_id:
                return self._decorate(meta)
        return None

    def secret_of(self, profile_id: str) -> str:
        path = self.toml_path(profile_id)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                return util.read_secret_from_toml(handle.read())
        except FileNotFoundError:
            return ""
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: 读取 secret 失败 %s: %s", path, exc)
            return ""

    def all_secrets(self) -> list[str]:
        return [s for s in (self.secret_of(meta["id"]) for meta in self._raw_profiles()) if s]

    def _decorate(self, meta: dict) -> dict:
        """给前端用的视图：绝不包含 secret，只给 has_secret。"""
        profile = dict(DEFAULT_PROFILE)
        for key in DEFAULT_PROFILE:
            if key in meta:
                profile[key] = meta[key]
        profile["id"] = meta["id"]
        profile["has_secret"] = bool(self.secret_of(meta["id"]))
        profile["toml_exists"] = os.path.exists(self.toml_path(meta["id"]))
        return profile

    # ------------------------------------------------------------------ 写入
    def save_profile(self, payload: dict) -> dict:
        """新建/更新 profile，并把渲染结果写进 profiles/<id>.toml。"""
        profile_id = str(payload.get("id") or "").strip() or uuid.uuid4().hex
        existing = {m.get("id"): m for m in self._raw_profiles()}

        meta = dict(DEFAULT_PROFILE)
        if profile_id in existing:
            meta.update({k: v for k, v in existing[profile_id].items() if k != "id"})
        for key in DEFAULT_PROFILE:
            if key in payload:
                meta[key] = payload[key]

        meta["name"] = str(meta.get("name") or "").strip() or "未命名配置"
        meta["network_name"] = str(meta.get("network_name") or "").strip()
        if not meta["network_name"]:
            raise ValueError("网络名称（network_name）不能为空")
        meta["hostname"] = str(meta.get("hostname") or "").strip()
        meta["ipv4"] = str(meta.get("ipv4") or "").strip()
        meta["dhcp"] = util.as_bool(meta.get("dhcp"))
        meta["disable_p2p"] = util.as_bool(meta.get("disable_p2p"))
        meta["enable_exit_node"] = util.as_bool(meta.get("enable_exit_node"))
        meta["location"] = str(meta.get("location") or "")
        meta["advanced"] = str(meta.get("advanced") or "")
        meta["options"] = _clean_options(payload.get("options"), meta.get("options"))
        socks5 = util.as_opt_int(meta.get("socks5_port"))
        mtu = util.as_opt_int(meta.get("mtu"))
        meta["socks5_port"] = socks5 if socks5 else ""
        meta["mtu"] = mtu if mtu else ""

        if not meta["dhcp"] and not meta["ipv4"]:
            raise ValueError("未开启 DHCP 时必须填写 VPN IPv4 地址（例如 10.144.0.5）")

        # secret 只在 toml 中落地：新值为空表示沿用旧 toml 里的值
        new_secret = payload.get("network_secret")
        secret = "" if new_secret is None else str(new_secret)
        if secret == "":
            secret = self.secret_of(profile_id)

        meta["id"] = profile_id
        toml_text = self.render_toml(meta, secret)
        # 落盘前先过一遍官方 parser：重复表、非法 Url、flags 类型错误等在这里被拦住
        self._validate_toml(toml_text)
        self._atomic_write(self.toml_path(profile_id), toml_text, mode=0o600)

        meta.pop("network_secret", None)
        profiles = [m for m in self._raw_profiles() if m.get("id") != profile_id]
        profiles.append(meta)
        self._write_profiles(profiles)
        decky.logger.info("decket: 已保存 profile %s (%s)", meta["name"], profile_id)
        return self._decorate(meta)

    def delete_profile(self, profile_id: str) -> bool:
        profiles = [m for m in self._raw_profiles() if m.get("id") != profile_id]
        if len(profiles) == len(self._raw_profiles()):
            return False
        self._write_profiles(profiles)
        try:
            os.remove(self.toml_path(profile_id))
        except FileNotFoundError:
            pass
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: 删除 toml 失败: %s", exc)
        if self.autostart_id() == profile_id:
            self.set_autostart(None)
        decky.logger.info("decket: 已删除 profile %s", profile_id)
        return True

    # ------------------------------------------------------------------ 渲染
    def render_toml(self, meta: dict, secret: str) -> str:
        """渲染 easytier v2.7.2 可接受的 toml。

        字段位置严格对齐官方源码：
        * 顶层 Config（config/toml.rs）：instance_name / hostname / dhcp / ipv4 /
          network_identity / [[peer]] / socks5_proxy / [flags]
        * [flags] 是 proto 的 Flags（common.proto），socks5 不是 flags 字段；
        * advanced 片段按官方字段清单自动归位：顶层字段放顶层，flags 键并入 [flags]，
          含表头的片段原样追加。
        """
        network_name = (meta.get("network_name") or "").strip()
        hostname = (meta.get("hostname") or "").strip()
        ipv4 = (meta.get("ipv4") or "").strip()
        socks5_port = util.as_opt_int(meta.get("socks5_port"))
        mtu = util.as_opt_int(meta.get("mtu"))
        advanced = (meta.get("advanced") or "").strip("\n")

        adv_lines = advanced.splitlines()
        first_table = next(
            (i for i, line in enumerate(adv_lines) if _TABLE_HEADER_RE.match(line)), None
        )
        leading = adv_lines[:first_table] if first_table is not None else adv_lines
        rest = adv_lines[first_table:] if first_table is not None else []

        top_area = []  # 归到顶层的行（含注释/空行，保持原顺序）
        flag_area = []  # 归到 [flags] 的行
        for line in leading:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                top_area.append(line)
                continue
            match = _KEY_LINE_RE.match(line)
            key = match.group(1) if match else ""
            if key and key != "flags" and key in CONFIG_TOP_LEVEL_KEYS:
                top_area.append(line)
            else:
                flag_area.append(line)

        adv_top_keys = {
            match.group(1)
            for line in top_area
            if (match := _KEY_LINE_RE.match(line))
        }

        lines = [
            "# deck-easytier 生成的 profile 配置（可手工编辑，保存时会被插件重写）",
            "# 注意：本文件包含 network_secret，请勿分享；插件只会在需要时读取。",
            "# 字段对齐 easytier v2.7.2：顶层为 Config，[flags] 内为 Flags。",
        ]
        if "instance_name" not in adv_top_keys:
            lines.append("instance_name = %s" % util.toml_str(network_name))
        if hostname and "hostname" not in adv_top_keys:
            lines.append("hostname = %s" % util.toml_str(hostname))

        if "dhcp" not in adv_top_keys:
            if util.as_bool(meta.get("dhcp")):
                lines.append("dhcp = true")
            else:
                lines.append("dhcp = false")
                if ipv4 and "ipv4" not in adv_top_keys:
                    if "/" not in ipv4:
                        ipv4 += "/24"
                    try:
                        ipv4 = str(ipaddress.IPv4Interface(ipv4))
                    except ValueError as exc:
                        raise ValueError("虚拟 IPv4 地址不合法：%s（%s）" % (ipv4, exc)) from exc
                    lines.append("ipv4 = %s" % util.toml_str(ipv4))

        # 官方 Config.socks5_proxy 是顶层 Url；默认只监听 127.0.0.1，
        # 需要 LAN 代理可在 advanced 里写 socks5_proxy = "socks5://0.0.0.0:1080" 覆盖。
        if socks5_port and "socks5_proxy" not in adv_top_keys:
            lines.append(
                "socks5_proxy = %s" % util.toml_str("socks5://127.0.0.1:%d" % socks5_port)
            )

        options = meta.get("options") or {}
        for list_key, field_name in OPTION_LIST_FIELDS.items():
            values = [str(v).strip() for v in (options.get(list_key) or []) if str(v).strip()]
            if values and field_name not in adv_top_keys:
                lines.append(
                    "%s = [%s]" % (field_name, ", ".join(util.toml_str(v) for v in values))
                )

        if top_area and any(line.strip() and not line.strip().startswith("#") for line in top_area):
            if lines[-1] != "":
                lines.append("")
            lines.append("# ---- advanced（顶层 Config 字段）----")
            lines.extend(top_area)

        lines.append("")
        lines.append("[network_identity]")
        lines.append("network_name = %s" % util.toml_str(network_name))
        lines.append("network_secret = %s" % util.toml_str(secret or ""))

        peers = [util.norm_peer_uri(x) for x in util.split_lines(meta.get("location"))]
        peers = [x for x in peers if x]
        if peers:
            lines.append("")
            for peer in peers:
                lines.append("[[peer]]")
                lines.append("uri = %s" % util.toml_str(peer))
                lines.append("")

        # FlagsInConfig 默认值（gen_default_flags）：default_protocol=tcp、mtu=1380、
        # enable_encryption=true、bind_device=true、disable_p2p=false、enable_exit_node=false。
        # 等默认值不写，避免把默认值写死。
        wanted = []
        if util.as_bool(meta.get("disable_p2p")):
            wanted.append(("disable_p2p", "disable_p2p = true"))
        if util.as_bool(meta.get("enable_exit_node")):
            wanted.append(("enable_exit_node", "enable_exit_node = true"))
        if mtu and mtu != 1380:
            wanted.append(("mtu", "mtu = %d" % mtu))

        flags_cfg = options.get("flags") or {}
        for key in OPTION_FLAG_BOOL_KEYS:
            if flags_cfg.get(key):
                wanted.append((key, "%s = true" % key))
        dev_name = str(options.get("dev_name") or "").strip()
        if dev_name:
            wanted.append(("dev_name", "dev_name = %s" % util.toml_str(dev_name)))
        recv_limit = util.as_opt_int(options.get("instance_recv_bps_limit"))
        if recv_limit:
            wanted.append(("instance_recv_bps_limit", "instance_recv_bps_limit = %d" % recv_limit))
        threads = util.as_opt_int(options.get("multi_thread_count"))
        if threads:
            wanted.append(("multi_thread_count", "multi_thread_count = %d" % threads))
        whitelist = [str(v).strip() for v in (options.get("relay_network_whitelist") or []) if str(v).strip()]
        if whitelist:
            wanted.append((
                "relay_network_whitelist",
                "relay_network_whitelist = %s" % util.toml_str(",".join(whitelist)),
            ))

        deduped = {}
        for key, line in wanted:
            deduped.setdefault(key, line)
        wanted = list(deduped.items())

        proxy_values = [str(v).strip() for v in (options.get("proxy_cidrs") or []) if str(v).strip()]
        for cidr in proxy_values:
            lines.append("")
            lines.append("[[proxy_network]]")
            lines.append("cidr = %s" % util.toml_str(cidr))

        flag_keys = {
            match.group(1) for line in flag_area if (match := _KEY_LINE_RE.match(line))
        }
        wanted = [(key, line) for key, line in wanted if key not in flag_keys]
        unknown = sorted(
            key
            for key in flag_keys
            if key not in FLAGS_IN_CONFIG_KEYS and key != "flags"
        )

        rest_has_flags_table = any(_FLAGS_HEADER_RE.match(line) for line in rest)

        if rest_has_flags_table:
            # advanced 自带 [flags] 表：UI 开关与 leading 里的 flags 键都并进去，避免整段被吞
            flag_pairs = []
            for line in flag_area:
                m = _KEY_LINE_RE.match(line)
                flag_pairs.append((m.group(1) if m else None, line))
            merged, _added = _merge_flags_table(rest, wanted + flag_pairs)
            if lines[-1] != "":
                lines.append("")
            lines.append("# ---- advanced（用户自定义片段，含表结构，原样追加）----")
            lines.extend(merged)
        else:
            if wanted or flag_area:
                if lines[-1] != "":
                    lines.append("")
                lines.append("[flags]")
                if unknown:
                    lines.append(
                        "# 注意：以下键不在 easytier v2.7.2 的 Flags 里，保存会被官方 parser 拒绝：%s"
                        % ", ".join(unknown)
                    )
                lines.extend(line for _key, line in wanted)
                lines.extend(flag_area)
            if rest:
                if lines[-1] != "":
                    lines.append("")
                lines.append("# ---- advanced（用户自定义片段，含表结构，原样追加）----")
                lines.extend(rest)

        return "\n".join(lines).rstrip("\n") + "\n"

    def _validate_toml(self, text: str) -> None:
        """用官方 easytier-core --check-config 校验渲染结果（含 advanced 片段）。"""
        validator = getattr(self, "validator", None)
        if validator is None:
            return
        ok, message = validator(text)
        if not ok:
            raise ValueError("easytier 拒绝了这份配置：%s" % (message or "check-config 失败"))

    @staticmethod
    def _atomic_write(path: str, text: str, mode: int = 0o600) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
        finally:
            os.chmod(tmp, mode)
        os.replace(tmp, path)

    # ------------------------------------------------------------------ 全局
    def autostart_id(self) -> Optional[str]:
        value = self._settings.getSetting(AUTOSTART_KEY, None)
        return value if isinstance(value, str) and value else None

    def set_autostart(self, profile_id: Optional[str]) -> Optional[str]:
        value = profile_id or None
        if value and not self.get_profile(value):
            raise ValueError("指定的 profile 不存在")
        self._settings.setSetting(AUTOSTART_KEY, value)
        return value

    def watchdog_enabled(self) -> bool:
        return util.as_bool(self._settings.getSetting(WATCHDOG_KEY, True), True)

    def set_watchdog(self, enabled: bool) -> bool:
        self._settings.setSetting(WATCHDOG_KEY, util.as_bool(enabled))
        return self.watchdog_enabled()
