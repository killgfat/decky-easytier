"""deck-easytier: 首次安装后自动补齐 EasyTier 二进制。

Decky 的「Install Plugin from zip」只会解压插件本体，不带 easytier-core / easytier-cli。
本模块在插件启动时检测 bin/，缺失就从官方 Release 下载 v2.7.2 并校验 SHA256 后写入，
用户无需再手动跑 install.sh。
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import tempfile
import urllib.request
import zipfile

import decky

import decket_util as util

ET_VERSION = "v2.7.2"
ET_ASSET = "easytier-linux-x86_64-%s.zip" % ET_VERSION
ET_URL = "https://github.com/EasyTier/EasyTier/releases/download/%s/%s" % (ET_VERSION, ET_ASSET)
MAX_BYTES = 80 * 1024 * 1024
# GitHub 直连失败时自动回退的加速前缀（可用 core_download_mirror / ET_DOWNLOAD_MIRROR 覆盖）
DEFAULT_MIRRORS = (
    "https://ghfast.top/",
    "https://gh-proxy.com/",
    "https://ghproxy.net/",
    "https://mirror.ghproxy.com/",
)

# 与 refs/easytier-2.7.2-linux-x86_64.zip 中官方二进制一致
EXPECTED_SHA256 = {
    "easytier-core": "f49cfa5474989eddae1bff258846437fc9cee2b5d0ea5dbe0343e63c36aa9366",
    "easytier-cli": "04c8b19a8c3058b09d6abbf2b4fdc08f8b17ad75e2b8b256a4e8d9df7bbee6b6",
}


class CoreInstaller:
    """下载 / 校验 / 落盘 easytier 二进制（只在缺失时执行）。"""

    def __init__(
        self,
        plugin_dir: str,
        runtime_dir: str,
        mirror: str = "",
        fetch=None,
        settings_dir: str = "",
    ) -> None:
        self.plugin_dir = plugin_dir
        self.bin_dir = util.resolve_bin_dir(plugin_dir, runtime_dir, settings_dir)
        self.runtime_dir = runtime_dir
        self.mirror = (mirror or "").strip()
        self.state = "idle"  # idle | downloading | done | error
        self.error = ""
        self._lock = asyncio.Lock()
        # fetch(url, dest_path) 可注入，便于离线测试
        self._fetch = fetch or self._http_fetch

    # ------------------------------------------------------------------ 查询
    @property
    def core_path(self) -> str:
        return os.path.join(self.bin_dir, "easytier-core")

    @property
    def cli_path(self) -> str:
        return os.path.join(self.bin_dir, "easytier-cli")

    def binaries_present(self) -> bool:
        return all(
            os.path.isfile(path) and os.access(path, os.X_OK)
            for path in (self.core_path, self.cli_path)
        )

    def status(self) -> dict:
        return {
            "state": self.state,
            "error": self.error,
            "mirror": bool(self.mirror),
            "version": ET_VERSION,
            "bin_available": self.binaries_present(),
        }

    def candidate_urls(self) -> list:
        """按优先级返回下载地址：用户镜像 → 官方直连 → 内置加速。"""
        urls = []
        if self.mirror:
            urls.append(self.mirror + ET_URL)
        urls.append(ET_URL)
        for item in DEFAULT_MIRRORS:
            if item and item != self.mirror:
                urls.append(item + ET_URL)
        seen = set()
        ordered = []
        for url in urls:
            if url not in seen:
                seen.add(url)
                ordered.append(url)
        return ordered

    def url(self) -> str:
        return self.candidate_urls()[0]

    # ------------------------------------------------------------------ 执行
    async def ensure(self, force: bool = False) -> bool:
        async with self._lock:
            if not force and self.binaries_present():
                self.state = "done"
                self.error = ""
                return True

            self.state = "downloading"
            self.error = ""
            decky.logger.info("decket: 开始下载 EasyTier %s: %s", ET_VERSION, self.url())
            try:
                await asyncio.to_thread(self._install_sync)
            except Exception as exc:  # noqa: BLE001
                self.state = "error"
                self.error = str(exc)[:300]
                decky.logger.error("decket: 下载 EasyTier 失败: %s", exc)
                return False

            self.state = "done"
            decky.logger.info("decket: EasyTier 已安装到 %s", self.bin_dir)
            return True

    # ------------------------------------------------------------------ 内部
    def _install_sync(self) -> None:
        try:
            os.makedirs(self.bin_dir, exist_ok=True)
            os.makedirs(self.runtime_dir, exist_ok=True)
        except OSError as exc:
            raise RuntimeError(
                "无法写入二进制目录 %s：%s；可用 DECKET_CORE_BIN 指定已有的 easytier-core" % (self.bin_dir, exc)
            ) from exc
        errors = []
        with tempfile.TemporaryDirectory(dir=os.path.dirname(self.bin_dir), prefix="core-dl-") as tmp:
            zip_path = os.path.join(tmp, "easytier.zip")
            for url in self.candidate_urls():
                for attempt in range(1, 3):
                    try:
                        decky.logger.info("decket: 尝试下载 %s（第 %d 次）", url, attempt)
                        self._fetch(url, zip_path)
                        self._extract(zip_path)
                        return
                    except Exception as exc:  # noqa: BLE001
                        errors.append("%s: %s" % (url.split("/")[2], exc))
                        decky.logger.warning("decket: 下载失败 %s: %s", url, exc)
            raise RuntimeError("所有下载源都失败：%s" % "；".join(errors))

    def _http_fetch(self, url: str, dest: str) -> None:
        request = urllib.request.Request(url, headers={"User-Agent": "deck-easytier/%s" % ET_VERSION})
        with urllib.request.urlopen(request, timeout=90) as response, open(dest, "wb") as out:
            total = 0
            while True:
                chunk = response.read(256 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_BYTES:
                    raise RuntimeError("下载文件超过 %d MB，已中止" % (MAX_BYTES // 1024 // 1024))
                out.write(chunk)

    def _extract(self, zip_path: str) -> None:
        try:
            archive = zipfile.ZipFile(zip_path)
        except zipfile.BadZipFile as exc:
            raise RuntimeError("下载的文件不是有效 zip（可能被代理/镜像返回了错误页）") from exc

        with archive:
            for name, expected in EXPECTED_SHA256.items():
                member = next(
                    (item for item in archive.namelist() if os.path.basename(item) == name),
                    None,
                )
                if member is None:
                    raise RuntimeError("压缩包里找不到 %s" % name)
                data = archive.read(member)
                digest = hashlib.sha256(data).hexdigest()
                if expected and digest != expected:
                    raise RuntimeError(
                        "%s 校验失败（期望 %s… 实际 %s…）；可手动把官方二进制放进 %s"
                        % (name, expected[:12], digest[:12], self.bin_dir)
                    )
                self._write_executable(os.path.join(self.bin_dir, name), data)

    @staticmethod
    def _write_executable(path: str, data: bytes) -> None:
        tmp = path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o755)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
        finally:
            os.chmod(tmp, 0o755)
        os.replace(tmp, path)
