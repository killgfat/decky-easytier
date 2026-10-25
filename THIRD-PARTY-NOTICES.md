# 第三方组件与许可证声明

本项目自身代码以 **BSD-3-Clause** 许可证发布，全文见 [LICENSE](LICENSE)。

项目在构建产物与运行过程中使用/依赖以下第三方组件，各自遵循其原始许可证：

| 组件 | 版本 | 许可证 | 与本项目的关系 |
| --- | --- | --- | --- |
| [@decky/api](https://www.npmjs.com/package/@decky/api) | 1.1.3 | LGPL-2.1 | 打包进 `plugin/dist/index.js`，提供前端与 backend 的 RPC 通道；许可证全文见 https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html |
| [@decky/ui](https://www.npmjs.com/package/@decky/ui) | 4.16.0 | LGPL-2.1 | 由 Decky Loader 在运行时注入（构建时 external，不打包、不分发） |
| [Svelte](https://svelte.dev/) | 5.x | MIT | 前端 UI 运行时，打包进 `plugin/dist/index.js` |
| [EasyTier](https://github.com/EasyTier/EasyTier) | v2.6.4 | LGPL-3.0 | 图标 `128x128.png` 取自该项目（`easytier-gui/src-tauri/icons/`），用于插件列表展示 | 核心 VPN。二进制**不随本仓库分发**，由 `out/install.sh` 从官方 Release 下载；插件仅以子进程方式调用未修改的二进制 |
| [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) | 运行时 | GPL-2.0 | 插件宿主。本项目不包含、不分发其代码，仅通过其公开 API 运行 |
| [decky-plugin-template](https://github.com/SteamDeckHomebrew/decky-plugin-template) | — | BSD-3-Clause | 项目骨架与 `plugin.json` / `main.py` 结构来源 |

## 说明

- `@decky/api` 以 LGPL-2.1 授权，本项目在 `dist/index.js` 中以打包形式包含它，并在此声明其许可证及上游全文地址。
  如需替换/重新链接该组件，可从 npm 获取同名同版本包后重新构建（`npm run build`）。
- EasyTier 二进制由用户设备在安装时从官方 Release 获取，本仓库不重新分发；其许可证与源码见上游仓库。
- 本项目在实现上参考了上述项目的公开文档与设计思路（见 [README](README.md#致谢)），未复制其源代码。
