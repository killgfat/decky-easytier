# 第三方组件与许可证声明

本项目自身代码以 **BSD-3-Clause** 发布，全文见 [LICENSE](../LICENSE)。

| 组件 | 版本 | 许可证 | 与本项目的关系 |
| --- | --- | --- | --- |
| [@decky/api](https://www.npmjs.com/package/@decky/api) | 1.1.3 | LGPL-2.1 | 打包进 `plugin/dist/index.js`，提供前端与 backend 的 RPC 通道。许可证全文见 [LGPL-2.1](licenses/LGPL-2.1.txt) |
| [@decky/ui](https://www.npmjs.com/package/@decky/ui) | 4.16.0 | LGPL-2.1 | 由 Decky Loader 在运行时注入（构建时 external，不打包、不分发）。许可证全文见 [LGPL-2.1](licenses/LGPL-2.1.txt) |
| [EasyTier](https://github.com/EasyTier/EasyTier) | v2.7.2 | LGPL-3.0 | 核心 VPN。源码仓库不包含二进制；Release 离线包转载官方未修改的 `easytier-core` / `easytier-cli`，轻量包安装后由用户设备从官方 Release 下载；插件只以子进程方式调用未修改的二进制。许可证全文见 [LGPL-3.0](licenses/LGPL-3.0.txt)，源码见上游仓库；插件图标 `128x128.png` 取自 `easytier-gui/src-tauri/icons/` |
| [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) | 运行时 | GPL-2.0 | 插件宿主。本项目不包含、不分发其代码，仅通过其公开 API 运行 |
| [decky-plugin-template](https://github.com/SteamDeckHomebrew/decky-plugin-template) | — | BSD-3-Clause | 项目骨架与 `plugin.json` / `main.py` 结构来源 |

## 说明

- `@decky/api` 以 LGPL-2.1 授权，本项目在 `dist/index.js` 中以打包形式包含它。
  如需替换/重新链接该组件，可从 npm 获取同名同版本包后重新构建（`npm run build`）。
- 源码仓库不包含 EasyTier 二进制。`decky-easytier-offline.zip` 内含官方 v2.7.2 未修改的
  `easytier-core` / `easytier-cli`，并随包附上本声明与 [LGPL-3.0](licenses/LGPL-3.0.txt) 全文；
  `decky-easytier.zip` 不内置二进制，由用户设备按需从官方 Release 下载。EasyTier 源码见上游仓库。
- 本项目在实现上参考了上述项目的公开文档与设计思路（见 [README](../README.md#致谢)），未复制其源代码。
