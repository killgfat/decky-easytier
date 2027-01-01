"""deck-easytier: Decky 插件 backend 入口。

面向 Steam Deck 的 EasyTier 多网络管理：profile CRUD、热切换、peer 表、开机自启、看门狗。
plugin_loader.service 以 root 身份运行，因此这里可以直接 spawn easytier-core（需要 TUN）。
"""
import asyncio
import os
import traceback

import decky

import decket_bootstrap
import decket_core
import decket_store
import decket_util


def _ok(**kwargs):
    payload = {"ok": True}
    payload.update(kwargs)
    return payload


def _err(message):
    return {"ok": False, "error": str(message)}


class Plugin:
    def __init__(self):
        self.loop = None
        self.store = None
        self.core = None
        self.installer = None
        self._autostart_task = None
        self._bootstrap_task = None

    # ------------------------------------------------------------------ 生命周期
    async def _main(self):
        self.loop = asyncio.get_event_loop()
        settings = decket_store.make_settings()
        self.store = decket_store.ProfileStore(
            settings, os.path.join(decky.DECKY_PLUGIN_RUNTIME_DIR, "profiles")
        )
        self.core = decket_core.CoreController(
            plugin_dir=decky.DECKY_PLUGIN_DIR,
            runtime_dir=decky.DECKY_PLUGIN_RUNTIME_DIR,
            log_dir=decky.DECKY_PLUGIN_LOG_DIR,
            store=self.store,
            settings_dir=decky.DECKY_PLUGIN_SETTINGS_DIR,
        )
        self.core.set_exit_callback(self._on_core_exit)
        # 保存 profile 时用官方 binary 校验渲染出的 toml（重复表/类型错误等）
        self.store.validator = self.core.validate_config

        mirror = os.environ.get("ET_DOWNLOAD_MIRROR", "") or str(
            settings.getSetting("core_download_mirror", "") or ""
        )
        self.installer = decket_bootstrap.CoreInstaller(
            plugin_dir=decky.DECKY_PLUGIN_DIR,
            runtime_dir=decky.DECKY_PLUGIN_RUNTIME_DIR,
            mirror=mirror,
            settings_dir=decky.DECKY_PLUGIN_SETTINGS_DIR,
        )
        decky.logger.info(
            "decket: 插件已加载（core=%s rpc=%s profiles=%s）",
            self.core.core_bin,
            self.core.rpc_portal,
            self.store.profiles_dir,
        )
        self._autostart_task = asyncio.create_task(self._autostart())
        self._bootstrap_task = asyncio.create_task(self._bootstrap_core())

    async def _unload(self):
        decky.logger.info("decket: 插件卸载，停止 core")
        for task_attr in ("_autostart_task", "_bootstrap_task"):
            task = getattr(self, task_attr)
            if task:
                task.cancel()
                setattr(self, task_attr, None)
        if self.core:
            await self.core.stop(reason="plugin unload")

    async def _uninstall(self):
        if self.core:
            await self.core.stop(reason="plugin uninstall")

    async def _migration(self):
        # 用户数据都在 settings/runtime 下，不需要从旧路径迁移
        return

    async def _bootstrap_core(self):
        """首次安装（zip 安装不带二进制）时自动下载 EasyTier core/cli。"""
        if os.environ.get("DECKET_CORE_BIN"):
            decky.logger.info("decket: 检测到 DECKET_CORE_BIN，跳过自动下载")
            return
        try:
            if self.installer.binaries_present():
                self.installer.state = "done"
                decky.logger.info("decket: bin/ 已存在 easytier 二进制")
                return
            decky.logger.info("decket: bin/ 缺少 easytier，开始自动下载")
            await self.installer.ensure()
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: 自动下载 core 异常: %s", exc)

    async def _on_core_exit(self, returncode):
        try:
            await decky.emit("core_exit", returncode)
        except Exception as exc:  # noqa: BLE001
            decky.logger.warning("decket: 发送 core_exit 事件失败: %s", exc)

    async def _autostart(self):
        """覆盖开机与 decky 重启两种场景：等到 core 空闲后拉起 autostart profile。"""
        try:
            await asyncio.sleep(4)
            profile_id = self.store.autostart_id()
            if not profile_id:
                return
            if self.core.is_running:
                return
            if not self.store.get_profile(profile_id):
                decky.logger.warning("decket: autostart profile 已不存在，跳过")
                return
            decky.logger.info("decket: autostart 拉起 profile %s", profile_id)
            await self.core.start(profile_id)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: autostart 失败: %s\n%s", exc, traceback.format_exc())

    # ------------------------------------------------------------------ serverAPI
    async def core_status(self):
        try:
            status = await asyncio.to_thread(self.core.status)
            status["autostart_id"] = self.store.autostart_id()
            status["watchdog_enabled"] = self.store.watchdog_enabled()
            status["profiles_count"] = len(self.store.list_profiles())
            installer = self.installer.status() if self.installer else {}
            target_version = installer.get("version", decket_bootstrap.ET_VERSION)
            status["bin_state"] = installer.get("state", "idle")
            status["bin_error"] = installer.get("error", "")
            status["bin_version"] = target_version
            installed = str(status.get("version") or "")
            custom_bin = bool(os.environ.get("DECKET_CORE_BIN"))
            status["bin_update_available"] = bool(
                not custom_bin
                and status.get("bin_available")
                and installed
                and not installed.startswith(target_version.lstrip("v"))
            )
            return _ok(status=status)
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: core_status 失败: %s", exc)
            return _err(exc)

    async def peer_table(self):
        try:
            peers = await asyncio.to_thread(self.core.peer_table)
            return _ok(peers=peers)
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: peer_table 失败: %s", exc)
            return _err(exc)

    async def list_profiles(self):
        try:
            return _ok(profiles=self.store.list_profiles())
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: list_profiles 失败: %s", exc)
            return _err(exc)

    async def load_profile(self, profile_id):
        try:
            profile = self.store.get_profile(profile_id)
            if not profile:
                return _err("配置不存在")
            return _ok(profile=profile)
        except Exception as exc:  # noqa: BLE001
            return _err(exc)

    async def save_profile(self, payload):
        try:
            if not isinstance(payload, dict):
                return _err("参数格式错误")
            profile = self.store.save_profile(payload)
            return _ok(profile=profile)
        except ValueError as exc:
            return _err(exc)
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: save_profile 失败: %s\n%s", exc, traceback.format_exc())
            return _err(exc)

    async def delete_profile(self, profile_id):
        try:
            if profile_id and self.core.is_running and self.core.profile_id == profile_id:
                await self.core.stop(reason="profile deleted")
            deleted = self.store.delete_profile(profile_id)
            if not deleted:
                return _err("配置不存在")
            return _ok()
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: delete_profile 失败: %s", exc)
            return _err(exc)

    async def start(self, profile_id):
        try:
            info = await self.core.start(profile_id)
            return _ok(pid=info.get("pid"))
        except ValueError as exc:
            return _err(exc)
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: start 失败: %s\n%s", exc, traceback.format_exc())
            return _err(exc)

    async def stop(self):
        try:
            stopped = await self.core.stop(reason="user")
            return _ok(stopped=stopped)
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: stop 失败: %s", exc)
            return _err(exc)

    async def set_autostart(self, profile_id):
        try:
            value = self.store.set_autostart(profile_id or None)
            return _ok(autostart_id=value)
        except ValueError as exc:
            return _err(exc)
        except Exception as exc:  # noqa: BLE001
            return _err(exc)

    async def set_watchdog(self, enabled):
        try:
            return _ok(watchdog_enabled=self.store.set_watchdog(bool(enabled)))
        except Exception as exc:  # noqa: BLE001
            return _err(exc)

    async def install_core(self):
        """手动触发 / 重试下载 EasyTier 二进制。"""
        try:
            if self.installer is None:
                return _err("插件尚未初始化")
            ok = await self.installer.ensure(force=True)
            if not ok:
                return _err(self.installer.error or "下载失败")
            return _ok(bin_state=self.installer.state, version=self.installer.status()["version"])
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: install_core 失败: %s", exc)
            return _err(exc)

    async def get_log(self):
        try:
            log = await asyncio.to_thread(self.core.get_log)
            return _ok(log=log)
        except Exception as exc:  # noqa: BLE001
            decky.logger.error("decket: get_log 失败: %s", exc)
            return _err(exc)
