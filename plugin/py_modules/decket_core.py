"""deck-easytier: easytier-core 生命周期管理（单实例 + 热切换 + 看门狗）。

参考 DeckyClash 的 CoreController 结构（subprocess spawn + monitor + 兜底 kill），
但按 SPEC 做了三点调整：
* 只按精确 PID 终止自己的子进程，绝不 pkill -f 匹配进程名（本机可能跑着其它 easytier）；
* rpc 端口通过命令行 --rpc-portal 显式指定（实测 toml 里的 rpc_portal 不生效）；
* 每次 start 都把 profile 渲染结果复制成 runtime/running.toml 再喂给 core，
  这样编辑 profile 源文件不会影响正在运行的实例。
"""
from __future__ import annotations

import asyncio
import os
import shutil
import time
from typing import Any, Awaitable, Callable, Optional

import decky

import decket_util as util

RPC_PORTAL = os.environ.get("DECKET_RPC_PORTAL", "127.0.0.1:15890")
PROBE_INTERVAL = 10.0  # 看门狗探测间隔（秒）
PROBE_MAX_FAILS = 3  # 连续失败多少次触发自动重启
STOP_TIMEOUT = 6.0

ExitCallback = Callable[[Optional[int]], Awaitable[None]]


class CoreController:
    def __init__(
        self,
        plugin_dir: str,
        runtime_dir: str,
        log_dir: str,
        store: Any,
        rpc_portal: str = RPC_PORTAL,
        settings_dir: str = "",
    ) -> None:
        self.plugin_dir = plugin_dir
        self.runtime_dir = runtime_dir
        self.log_dir = log_dir
        self.store = store
        self.rpc_portal = rpc_portal

        os.makedirs(self.runtime_dir, exist_ok=True)
        os.makedirs(self.log_dir, exist_ok=True)

        self.bin_dir = util.resolve_bin_dir(plugin_dir, runtime_dir, settings_dir)
        self.core_bin = os.environ.get("DECKET_CORE_BIN") or os.path.join(
            self.bin_dir, "easytier-core"
        )
        self.cli_bin = os.environ.get("DECKET_CLI_BIN") or os.path.join(
            self.bin_dir, "easytier-cli"
        )
        self.log_path = os.path.join(self.log_dir, "core.log")
        self.running_toml = os.path.join(self.runtime_dir, "running.toml")
        self.panic_log = os.path.join(self.runtime_dir, "easytier-panic.log")

        self._process: Optional[asyncio.subprocess.Process] = None
        self._logfile = None
        self._profile_id: Optional[str] = None
        self._profile_name: Optional[str] = None
        self._started_at: Optional[float] = None
        self._monitor_task: Optional[asyncio.Task] = None
        self._watchdog_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
        self._exit_callback: Optional[ExitCallback] = None
        self._auto_restarted = False
        self._last_error: str = ""

    # ------------------------------------------------------------------ 基础
    @property
    def is_running(self) -> bool:
        return bool(self._process and self._process.returncode is None)

    @property
    def profile_id(self) -> Optional[str]:
        return self._profile_id

    def set_exit_callback(self, callback: Optional[ExitCallback]) -> None:
        self._exit_callback = callback

    def bin_available(self) -> bool:
        return os.path.isfile(self.core_bin) and os.access(self.core_bin, os.X_OK)

    # ------------------------------------------------------------------ 启动
    async def start(self, profile_id: str, _from_watchdog: bool = False) -> dict:
        """启动指定 profile；若已有别的实例在跑，先停再起（热切换）。"""
        async with self._lock:
            return await self._start_locked(profile_id, _from_watchdog)

    async def _start_locked(self, profile_id: str, _from_watchdog: bool = False) -> dict:
        """start 的实际实现，调用方必须已持有 self._lock（看门狗复用同一把锁）。"""
        profile = self.store.get_profile(profile_id)
        if not profile:
            raise ValueError("profile 不存在")

        source_toml = self.store.toml_path(profile_id)
        if not os.path.isfile(source_toml):
            raise ValueError("profile 配置文件缺失，请重新保存该配置")

        if self.is_running:
            await self._terminate()

        if not self.bin_available():
            raise RuntimeError(
                "未找到 easytier-core，请先运行 install.sh 或把二进制放到 %s" % self.core_bin
            )

        # 渲染副本：编辑源文件不影响运行实例
        shutil.copyfile(source_toml, self.running_toml)
        os.chmod(self.running_toml, 0o600)

        command = [self.core_bin, "-c", self.running_toml, "--rpc-portal", self.rpc_portal]
        self._profile_id = profile_id
        self._profile_name = profile.get("name") or profile_id
        self._started_at = time.time()
        self._auto_restarted = False
        self._last_error = ""

        self._open_logfile()
        self._append_log(
            "[decky] 启动 profile=%s rpc=%s" % (self._profile_name, self.rpc_portal)
        )
        decky.logger.info("decket: 启动 core: %s", " ".join(command))
        try:
            self._process = await asyncio.create_subprocess_exec(
                *command,
                stdout=self._logfile,
                stderr=asyncio.subprocess.STDOUT,
                env=util.child_env(),
                cwd=self.runtime_dir,
            )
        except Exception as exc:  # noqa: BLE001
            self._close_logfile()
            self._process = None
            self._profile_id = None
            self._started_at = None
            self._last_error = str(exc)
            decky.logger.error("decket: 启动 core 失败: %s", exc)
            raise RuntimeError("启动 easytier-core 失败: %s" % exc) from exc

        decky.logger.info("decket: core pid=%s", self._process.pid)
        self._monitor_task = asyncio.create_task(self._monitor_exit(self._process))
        if not _from_watchdog:
            self._watchdog_task = asyncio.create_task(self._watchdog_loop())
        return {"pid": self._process.pid}

    async def stop(self, reason: str = "user") -> bool:
        async with self._lock:
            was_running = self.is_running
            await self._terminate()
            if was_running:
                self._append_log("[decky] 已停止 core（%s）" % reason)
            return was_running

    # ------------------------------------------------------------------ 内部
    async def _terminate(self) -> None:
        """精确终止自己的子进程（不发 pkill / 不按进程名匹配）。"""
        current = asyncio.current_task()
        for task_attr in ("_watchdog_task", "_monitor_task"):
            task = getattr(self, task_attr)
            if task is not None and task is not current:
                task.cancel()
                setattr(self, task_attr, None)

        proc = self._process
        self._process = None
        self._profile_id = None
        self._profile_name = None
        self._started_at = None

        if proc is not None and proc.returncode is None:
            decky.logger.info("decket: 终止 core pid=%s", proc.pid)
            try:
                proc.terminate()
            except ProcessLookupError:
                pass
            except Exception as exc:  # noqa: BLE001
                decky.logger.error("decket: terminate 失败，改用 kill: %s", exc)
                try:
                    proc.kill()
                except Exception:  # noqa: BLE001
                    pass
            try:
                await asyncio.wait_for(proc.wait(), timeout=STOP_TIMEOUT)
            except asyncio.TimeoutError:
                decky.logger.warning("decket: core 未在 %.0fs 内退出，强制 kill", STOP_TIMEOUT)
                try:
                    proc.kill()
                    await asyncio.wait_for(proc.wait(), timeout=3)
                except Exception:  # noqa: BLE001
                    pass

        self._close_logfile()
        self._sanitize_panic_log()

    def _open_logfile(self) -> None:
        try:
            if os.path.exists(self.log_path) and os.path.getsize(self.log_path) > 2 * 1024 * 1024:
                os.replace(self.log_path, self.log_path + ".1")
        except OSError:
            pass
        self._logfile = open(self.log_path, "a", encoding="utf-8", buffering=1)
        try:
            os.chmod(self.log_path, 0o600)
        except OSError:
            pass

    def _close_logfile(self) -> None:
        if self._logfile is not None:
            try:
                self._logfile.close()
            except Exception:  # noqa: BLE001
                pass
            self._logfile = None

    def _append_log(self, line: str) -> None:
        """给 core.log 追加一行插件侧记录（带时间戳）。"""
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(self.log_path, "a", encoding="utf-8") as handle:
                handle.write("%s %s\n" % (stamp, line))
            os.chmod(self.log_path, 0o600)
        except OSError as exc:
            decky.logger.error("decket: 写 core.log 失败: %s", exc)
        decky.logger.info("decket: %s", line)

    async def _monitor_exit(self, proc: asyncio.subprocess.Process) -> None:
        try:
            returncode = await proc.wait()
        except asyncio.CancelledError:
            raise
        if self._process is not proc:
            return
        decky.logger.warning("decket: core 退出 code=%s", returncode)
        self._last_error = "core 退出（code=%s）" % returncode
        self._append_log("[decky] core 进程退出，code=%s" % returncode)
        self._profile_id = None
        self._started_at = None
        self._close_logfile()
        if self._exit_callback is not None:
            try:
                await self._exit_callback(returncode)
            except Exception as exc:  # noqa: BLE001
                decky.logger.error("decket: exit callback 异常: %s", exc)

    # ------------------------------------------------------------------ 看门狗
    async def _watchdog_loop(self) -> None:
        fails = 0
        current = self._process
        try:
            while True:
                await asyncio.sleep(PROBE_INTERVAL)
                if not self.is_running or self._process is not current:
                    return
                if not self.store.watchdog_enabled():
                    fails = 0
                    continue
                ok = await asyncio.to_thread(self._probe_rpc)
                if ok:
                    fails = 0
                    self._auto_restarted = False
                    continue
                fails += 1
                self._append_log(
                    "[decky-watchdog] rpc 探测超时（%d/%d）" % (fails, PROBE_MAX_FAILS)
                )
                if fails < PROBE_MAX_FAILS:
                    continue
                if self._auto_restarted:
                    self._append_log("[decky-watchdog] 自动重启后仍不可用，停止 core 并放弃")
                    await self._terminate()
                    return
                self._auto_restarted = True
                fails = 0
                self._append_log("[decky-watchdog] 触发自动重启（同 profile）")
                profile_id = self._profile_id
                async with self._lock:
                    await self._terminate()
                    if not profile_id:
                        return
                    try:
                        await self._start_locked(profile_id, _from_watchdog=True)
                    except Exception as exc:  # noqa: BLE001
                        self._append_log("[decky-watchdog] 自动重启失败: %s" % exc)
                        return
                current = self._process
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: watchdog 异常: %s", exc)

    def _probe_rpc(self) -> bool:
        code, _out, _err = util.run_cmd(
            [self.cli_bin, "-p", self.rpc_portal, "-o", "json", "peer"],
            timeout=6.0,
            cwd=self.runtime_dir,
        )
        return code == 0

    def _sanitize_panic_log(self) -> None:
        """easytier 崩溃日志可能含配置，收紧权限（校验流程里会直接删除）。"""
        try:
            if os.path.exists(self.panic_log):
                os.chmod(self.panic_log, 0o600)
        except OSError:
            pass

    # ------------------------------------------------------------------ 查询
    def validate_config(self, text: str) -> tuple:
        """用官方 --check-config 校验 toml 文本，返回 (ok, 错误摘要[已脱敏])。"""
        if not self.bin_available():
            return True, ""
        path = os.path.join(self.runtime_dir, "validate.toml")
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            code, out, err = util.run_cmd(
                [self.core_bin, "-c", path, "--check-config"], timeout=15.0, cwd=self.runtime_dir
            )
            self._sanitize_panic_log()
            if code == 0:
                return True, ""
            detail = (err or out or "").strip()
            detail = util.mask_text(detail, self.store.all_secrets())
            return False, detail[-400:] if detail else ("check-config rc=%s" % code)
        except Exception as exc:  # noqa: BLE001
            decky.logger.warning("decket: 校验配置失败: %s", exc)
            return True, ""
        finally:
            try:
                os.remove(path)
            except OSError:
                pass

    def version(self) -> str:
        code, out, err = util.run_cmd([self.core_bin, "-V"], timeout=5.0, cwd=self.runtime_dir)
        text = (out or err or "").strip()
        if code != 0 or not text:
            return ""
        parts = text.split()
        return parts[1] if len(parts) > 1 else text

    def cli_json(self, *args: str, timeout: float = 6.0) -> Any:
        code, out, _err = util.run_cmd(
            [self.cli_bin, "-p", self.rpc_portal, "-o", "json", *args],
            timeout=timeout,
            cwd=self.runtime_dir,
        )
        if code != 0:
            return None
        return util.parse_json(out)

    def current_ipv4(self) -> str:
        node = self.cli_json("node")
        if isinstance(node, dict):
            addr = node.get("ipv4_addr") or ""
            if isinstance(addr, str) and addr:
                return addr.split("/")[0]
        return ""

    def peer_table(self) -> list:
        """peer 表：字段名以 easytier-cli -o json peer 实测为准。

        实测字段：cidr/ipv4/hostname/cost/lat_ms/loss_rate/rx_bytes/tx_bytes/
        tunnel_proto/nat_type/id/version。cost 为 "Local"（自己）、"p2p"（直连）
        或数字跳数（经 relay 转发）。via_hop 从 -o json route 的
        next_hop_hostname 取，p2p 时是 "DIRECT"。
        """
        rows = self.cli_json("peer")
        if not isinstance(rows, list):
            return []
        routes = self.cli_json("route")
        hops = {}
        if isinstance(routes, list):
            for route in routes:
                if not isinstance(route, dict):
                    continue
                ip = str(route.get("ipv4") or "").split("/")[0]
                hop = str(route.get("next_hop_hostname") or "")
                if ip and hop and hop.upper() != "DIRECT":
                    hops[ip] = hop

        peers = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            cost = str(row.get("cost") or "")
            if cost.lower() == "local":
                continue
            ip = str(row.get("ipv4") or "")
            connection = "p2p" if cost.lower() == "p2p" else "relay"
            via_hop = "" if connection == "p2p" else hops.get(ip, "")
            peers.append(
                {
                    "hostname": str(row.get("hostname") or ip or "unknown"),
                    "ip": ip,
                    "latency_ms": _to_float(row.get("lat_ms")),
                    "connection": connection,
                    "cost": cost,
                    "via_hop": via_hop,
                    "tunnel_proto": str(row.get("tunnel_proto") or ""),
                    "loss_rate": str(row.get("loss_rate") or ""),
                    "rx_bytes": str(row.get("rx_bytes") or ""),
                    "tx_bytes": str(row.get("tx_bytes") or ""),
                    "version": str(row.get("version") or ""),
                }
            )
        peers.sort(key=lambda p: (p["connection"] != "relay", p["hostname"].lower()))
        return peers

    def status(self) -> dict:
        running = self.is_running
        ipv4 = ""
        peer_count = 0
        rpc_ok = False
        if running:
            ipv4 = self.current_ipv4()
            peers = self.peer_table()
            rpc_ok = bool(ipv4) or bool(peers)
            peer_count = len(peers)
        return {
            "running": running,
            "profile_id": self._profile_id,
            "profile_name": self._profile_name,
            "version": self.version() if self.bin_available() else "",
            "bin_available": self.bin_available(),
            "ipv4": ipv4,
            "peer_count": peer_count,
            "rpc_ok": rpc_ok,
            "rpc_portal": self.rpc_portal,
            "started_at": self._started_at,
            "uptime_s": int(time.time() - self._started_at) if running and self._started_at else 0,
            "last_error": self._last_error,
        }

    def get_log(self, lines: int = 30) -> str:
        try:
            with open(self.log_path, "r", encoding="utf-8", errors="replace") as handle:
                tail = handle.readlines()[-lines:]
        except FileNotFoundError:
            return "（暂无日志）"
        except Exception as exc:  # noqa: BLE001
            return "（读取日志失败: %s）" % exc
        masked = util.mask_text("".join(tail).rstrip("\n"), self.store.all_secrets())
        return masked or "（暂无日志）"


def _to_float(value: Any) -> Optional[float]:
    try:
        text = str(value).strip()
        if not text or text == "-":
            return None
        return round(float(text), 2)
    except Exception:  # noqa: BLE001
        return None
