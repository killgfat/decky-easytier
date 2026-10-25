# Decky Easytier

> Steam Deck 上的 EasyTier 多网络管理器（Decky Loader 插件）。项目 ID 为 `deck-easytier`，插件列表里显示为 **Decky Easytier**。

[![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD_3--Clause-blue.svg)](LICENSE)
![Platform](https://img.shields.io/badge/Platform-SteamOS%20%7C%20Decky%20Loader-1a9fff)
![EasyTier](https://img.shields.io/badge/EasyTier-v2.6.4-59bf40)
![Decky API](https://img.shields.io/badge/Decky%20API-v1-8a2be2)

把 [EasyTier](https://github.com/EasyTier/EasyTier) 的多网络配置搬进 Steam Deck 的快捷访问菜单（QAM）：
为「家里管理网」「公司内网」各存一份 profile，下拉一选即热切换，并实时显示 peer 是 p2p 还是 relay。

## 特性

| 功能 | 说明 |
| --- | --- |
| 多 profile | 新建 / 编辑 / 删除，字段对齐 EasyTier 官方配置；保存前用官方 `--check-config` 校验 |
| 热切换 | 运行中切换 profile 会先停旧实例再起新实例，同一时间只跑一个 core |
| 节点列表 | hostname / 虚拟 IP / 延迟 / p2p·relay；每行可聚焦，**按 A 复制该节点 IP** |
| 开机自启 | 主面板勾选后持久化，Decky 重启或开机自动拉起该 profile |
| 看门狗 | 定时探测 RPC，连续失败自动同 profile 重启一次；再失败则停止并留痕 |
| 离线可用 | Release 附件内置 EasyTier v2.6.4 二进制；也可由插件在运行时自动下载（SHA256 校验） |
| 原生 UI | 全部使用 `@decky/ui` 组件（PanelSection / Field / ToggleField / DialogButton / ModalRoot…），手柄可完整导航 |

## 安装

### 方式一：离线包（推荐）

从 [Releases](https://github.com/killgfat/decky-easytier/releases) 下载 `decky-easytier-offline.zip`，它已经内置
`easytier-core` / `easytier-cli`（v2.6.4），安装后无需联网下载。

1. Decky Loader → 设置 → 打开 **Developer mode**
2. **Install Plugin from zip** → 选择 `decky-easytier-offline.zip`
3. 打开 QAM，出现 **Decky Easytier** 面板即可

### 方式二：轻量包 + 运行时下载

安装不含二进制的 zip 后，插件首次启动会检测二进制；缺失时自动从官方 Release 下载 v2.6.4
（SHA256 校验，多个镜像回退，失败可在面板里重试）。

> 二进制会写到 `$DECKY_PLUGIN_RUNTIME_DIR/bin/`（`~/homebrew/data/deck-easytier/bin`），
> 不写插件目录——Decky 商店更新会清空插件目录。

### 卸载

Decky 设置里卸载插件即可。用户数据保留在：

```
~/homebrew/settings/deck-easytier/settings.json   profile 索引（不含密钥）
~/homebrew/data/decky-easytier/profiles/*.toml    profile 配置（含 network_secret，权限 0600）
~/homebrew/logs/decky-easytier/core.log           core 日志（读取时脱敏）
```

## 使用

### 主面板

| 控件 | 说明 |
| --- | --- |
| 连接 | 开关。打开启动当前配置，关闭停止 core |
| 配置 | 下拉选择 profile；旁边的铅笔按钮打开「配置管理」 |
| 开机自动连接 | 为当前选中的 profile 设置自启 |
| 看门狗 | core 意外退出时自动拉起 |
| 节点 | 运行后显示 peer 列表，逐行聚焦后按 **A** 复制该节点 IP |

### 配置管理（二级）

- 每行一个 profile：名称、网络名、虚拟 IP、是否已设密钥
- 行尾 `⋯` 打开操作菜单：**编辑** / **删除**
- 底部：**＋ 新建配置**、**关闭**

### 编辑配置（三级）

基础字段：

| 字段 | 说明 |
| --- | --- |
| 配置名称 | 只在本插件内显示 |
| 网络名称 / 密码 | 对应 `network_name` / `network_secret`，密码留空表示不修改 |
| 虚拟 IPv4 / DHCP | 不勾 DHCP 时必须填写，例如 `10.144.0.5`（默认 /24） |
| Peer 服务器 | 初始节点，逐条添加，支持 `udp://` `tcp://` `wss://` |

高级设置（折叠）按官方 GUI 提供结构化开关，不需要手写 TOML：

- **开关**：禁用 P2P、仅 P2P、作为出口节点、延迟优先、多线程、不创建 TUN、私有模式、转发所有 Peer RPC
- **网络**：主机名、设备名（`dev_name`）、MTU、SOCKS5 端口、接收限速
- **代理与路由**：子网代理、监听器、出口节点、中转白名单、手动路由、映射监听

保存时渲染为官方 TOML（`[[proxy_network]]`、`listeners`、`exit_nodes`、`routes`、`[flags]` 等），
并先跑一遍 `easytier-core --check-config`，非法配置会被拒绝并提示原因。

底部按钮：**取消** / **删除** / **保存**。

## 键位

| 按键 | 行为 |
| --- | --- |
| 上下 | 在分区、配置行、节点行之间移动（面板会跟随滚动） |
| A | 执行当前项（启动/停止、进入编辑、复制节点 IP…） |
| B | 返回 / 关闭弹窗 |

## 数据与隐私

- `network_secret` **只存在于** `profiles/*.toml`，不写入 `settings.json`，也不出现在日志里
- 日志接口在返回前会脱敏 `network_secret`
- 插件只写 `DECKY_PLUGIN_SETTINGS_DIR` / `DECKY_PLUGIN_RUNTIME_DIR` / `DECKY_PLUGIN_LOG_DIR`
- 不会连接任何第三方服务；下载 core 只访问 GitHub Release 及其镜像

## 开发

需要 Node.js ≥ 20、Python ≥ 3.11。

```bash
cd plugin
npm install --registry=https://registry.npmmirror.com
npm run build        # vite → dist/index.js（单文件 ESM）
```

打包（zip 顶层目录必须是 `deck-easytier/`，否则 Decky 无法识别）：

```bash
cd ..
rm -rf build && mkdir -p build/deck-easytier
cp -a plugin/plugin.json plugin/main.py plugin/py_modules plugin/dist \
      plugin/package.json plugin/README.md build/deck-easytier/
(cd build && zip -r ../decky-easytier.zip deck-easytier)
```

若要把二进制一起打进去，额外复制到 `build/deck-easytier/bin/`。

### 关键实现说明

- **前端必须映射全局变量**：Decky 的 webview 没有 importmap，react / @decky/ui 通过
  `window.SP_REACT` / `DFL` 注入，构建时用 `rollup-plugin-external-globals` 改写；
  否则加载时报 “failed to load modules”。
- **`package.json` 必须打进 zip**：Decky 只有看到 `type: module` 才按 ESM 加载 `dist/index.js`。
- **二进制不能写插件目录**：插件目录可能属于 root，写入会 `PermissionError 13`；
  统一落到 `DECKY_PLUGIN_RUNTIME_DIR/bin`（已有 `plugin/bin` 时优先复用）。

## 常见问题

**Q：装完 Decky 里不显示 / 报 “failed to load modules”？**
确认 zip 里含 `package.json`，且 `dist/index.js` 中没有裸 `import "react"`。

**Q：下载 core 一直失败？**
网络访问 GitHub 受限。改用 Release 里的离线包，或手动把 `easytier-core` / `easytier-cli`
放进 `~/homebrew/data/decky-easytier/bin/` 并 `chmod +x`。

**Q：保存配置提示校验失败？**
配置会被官方 parser 拒绝（重复表、非法 IPv4、flags 类型错误等）。按提示修正；高级项里的
多值字段用逗号分隔。

**Q：切换配置后节点列表为空？**
等待打洞完成，或检查 Peer 服务器地址；严格 NAT 下可开启「仅 P2P」之外的中转选项。

## 许可证

本项目使用 [BSD-3-Clause](LICENSE)。

第三方组件与许可证见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)：
`@decky/api`（LGPL-2.1，打包进前端）、`@decky/ui`（LGPL-2.1，运行时注入）、EasyTier（LGPL-3.0，二进制单独分发）。

## 致谢

- [EasyTier](https://github.com/EasyTier/EasyTier) —— 组网核心
- [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) —— 插件框架
- [DeckyClash](https://github.com/chenx-dust/DeckyClash)、[decky-lsfg-vk](https://github.com/xXJSONDeruloXx/decky-lsfg-vk) —— UI 交互参考
