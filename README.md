# Decky Easytier

> Steam Deck 上的 EasyTier 多网络管理器（Decky Loader 插件）。项目 ID 为 `deck-easytier`，插件列表里显示为 **Decky Easytier**。

[![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD_3--Clause-blue.svg)](LICENSE)
![Platform](https://img.shields.io/badge/Platform-SteamOS%20%7C%20Decky%20Loader-1a9fff)
![EasyTier](https://img.shields.io/badge/EasyTier-v2.7.2-59bf40)
![Decky API](https://img.shields.io/badge/Decky%20API-v1-8a2be2)

把 [EasyTier](https://github.com/EasyTier/EasyTier) 的多网络配置搬进 Steam Deck 的快捷访问菜单（QAM）：
为「家里管理网」「公司内网」各存一份 profile，下拉一选即热切换，并实时显示 peer 是 p2p 还是 relay。

## 特性

| 功能 | 说明 |
| --- | --- |
| 多 profile | 新建 / 编辑 / 删除，字段对齐 EasyTier 官方配置，保存前用官方 `--check-config` 校验 |
| 热切换 | 运行中切换 profile 会先停旧实例再起新实例，同一时间只跑一个 core |
| 节点列表 | hostname / 虚拟 IP / 延迟 / p2p·relay；每行可聚焦，按 **A** 复制该节点 IP |
| 开机自启 / 看门狗 | 自启持久化；core 意外退出时自动拉起 |
| 离线可用 | Release 附件内置 EasyTier v2.7.2；也可运行时自动下载（SHA256 校验、镜像回退） |
| 原生 UI | 全部使用 `@decky/ui` 组件，三级页面，手柄可完整导航 |

## 安装

从 [Releases](https://github.com/killgfat/decky-easytier/releases) 下载 `decky-easytier-offline.zip`，
Decky → Developer mode → **Install Plugin from zip**。

详细步骤、升级与卸载见 [docs/install.md](docs/install.md)。

## 使用

主面板：连接开关、配置下拉（右侧铅笔进入管理）、自启、看门狗、节点列表。
配置管理页通过行尾 `⋯` 编辑/删除；编辑页里高级设置按官方 GUI 提供开关，无需手写 TOML。

界面说明与键位见 [docs/usage.md](docs/usage.md)，字段说明见 [docs/configuration.md](docs/configuration.md)。

## 文档

| 文档 | 内容 |
| --- | --- |
| [docs/install.md](docs/install.md) | 安装、升级、卸载、数据目录 |
| [docs/usage.md](docs/usage.md) | 三级界面、键位、数据与隐私 |
| [docs/configuration.md](docs/configuration.md) | 基础字段、高级开关、TOML 渲染规则与示例 |
| [docs/development.md](docs/development.md) | 构建、打包、CI、关键实现说明 |
| [docs/faq.md](docs/faq.md) | 常见问题 |
| [docs/third-party-notices.md](docs/third-party-notices.md) | 第三方组件与许可证 |

## 许可证

本项目使用 [BSD-3-Clause](LICENSE)。第三方组件见 [docs/third-party-notices.md](docs/third-party-notices.md)。

## 致谢

- [EasyTier](https://github.com/EasyTier/EasyTier) —— 组网核心与图标
- [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) —— 插件框架
- [DeckyClash](https://github.com/chenx-dust/DeckyClash)、[decky-lsfg-vk](https://github.com/xXJSONDeruloXx/decky-lsfg-vk) —— UI 交互参考
