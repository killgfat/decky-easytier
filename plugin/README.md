# deck-easytier

在 Steam Deck 的 **Decky Loader** QAM 面板里管理多个 [EasyTier](https://github.com/EasyTier/EasyTier) 网络：
一个「家里管理网」、若干「游戏大厅临时网」，下拉一选即热切换，还能看到 peer 的 p2p / relay 状态。

- 插件版本：0.1.3
- 内置/配套 EasyTier：**v2.7.2**（钉死版本，二进制由 install.sh 放到 `bin/`）
- 权限：Decky 的 `plugin_loader.service` 以 root 运行，插件直接拉起 `easytier-core` 建 TUN，无需 sudo/polkit。

## 功能

| 功能 | 说明 |
| --- | --- |
| 多 profile 管理 | 新建 / 编辑 / 删除，字段见下表；删除需二次确认 |
| 热切换 | 下拉选中另一个 profile 会先停旧实例再起新实例，一次只跑一个 core |
| 状态区 | 运行徽标、当前 profile、VPN IPv4、peer 数、在线时长、core 版本 |
| peer 表 | hostname / 虚拟 IP / 延迟 / p2p·relay；**relay 行高亮黄色**，并显示经过的中转节点 |
| 开机自启 | 勾选后写入设置，Decky 重启或开机时自动拉起该 profile |
| 看门狗 | 运行中每 10s 探测一次 RPC，连续 3 次失败自动用同一 profile 重启一次，随后仍失败则停止并留痕 |
| 日志 | 面板内查看 core.log 最后 30 行，**自动对网络密钥脱敏** |

## 安装

### 方式一：Decky 直接安装（推荐）

从 Release 下载 `decky-easytier.zip` → Decky → 设置（Developer 模式）→ **Install Plugin from zip**。
插件首次启动会自动从官方 Release 下载 EasyTier v2.7.2 到 `bin/`（SHA256 校验），
失败时面板会提示并可「重试下载」；也可设置 `core_download_mirror` / `ET_DOWNLOAD_MIRROR` 走镜像。

### 方式二：install.sh（离线 / 自带二进制）

```bash
# 把 decky-easytier.zip 和 install.sh 放到同一目录
chmod +x install.sh
./install.sh
```

脚本会：下载 EasyTier v2.7.2 的 `easytier-core` / `easytier-cli` 到插件 `bin/` → 解压插件到
`/home/deck/homebrew/plugins/deck-easytier/` → `chown -R deck:deck` → 重启 `plugin_loader.service`。

重装是幂等的（先清空旧插件目录，旧 `bin/` 会备份复用）。已经自己放好二进制的可以用
`./install.sh --skip-binary`。卸载：`./install.sh uninstall [--purge]`。

## 面板结构（对齐 EasyTier 官方 GUI）

默认只显示最常用的四项，其余收进「高级设置」：

| 区域 | 字段 |
| --- | --- |
| 状态 / 切换器 | profile 下拉（选中即热切换）、启动/停止、VPN IP、节点数、core 版本、开机自启 |
| 基础设置 | 配置名称、虚拟 IPv4 + 自动分配（DHCP）、网络名称、网络密码、Peer 服务器（逐条添加/删除） |
| 高级设置（默认收起） | 主机名、SOCKS5 端口、MTU、禁用 P2P、允许作为出口节点、advanced TOML |

分组参考官方 GUI 的 `Config.vue`：基础区 = 虚拟 IP/DHCP → 网络名/密码 → 初始节点；
其余 flags、hostname、dev_name、监听地址等在官方同样是折叠的 `advanced_settings` 面板。

## 使用

1. 打开 QAM（`...` 键）→ Decky → **EasyTier**。
2. 点「+ 新建」填一份配置（见下表的字段说明），保存。
3. 点「启动」，状态区变绿后 peer 表开始出现节点。
4. 想换网络：直接在下拉里选另一份配置，插件会热切换到它。
5. 想开机就联上：勾选「开机自动连接」。

## profile 字段

| 字段 | 说明 |
| --- | --- |
| 显示名称 | 面板里显示的名字，可重复 |
| 网络名称 `network_name` | **必填**，要加入的 EasyTier 网络名 |
| 网络密钥 `network_secret` | 可为空（无密钥网络）。编辑时留空 = 保持原密钥不变 |
| 主机名 `hostname` | 留空使用设备默认主机名（EasyTier 不写 hostname 时取系统主机名） |
| DHCP | 勾选则由 EasyTier 自动分配 IP；不勾必须填虚拟 IPv4 |
| 虚拟 IPv4 | 例如 `10.144.0.5`（与网络内其它节点同网段） |
| 对等节点 | 每行一个：`udp://host:port`、`tcp://host:port`、`wss://...`、`derp://host`；只写 `host:port` 默认按 tcp；DERP 需强密码（≥16 字节、至少两类字符）|
| SOCKS5 端口 | 留空关闭；填了会写官方顶层字段 `socks5_proxy = "socks5://127.0.0.1:<port>"`，**只监听本机**（避免无认证代理暴露到局域网） |
| MTU | 留空用官方默认 1380；v2.7.2 实测开启加密时 TUN 实际 MTU = 设定值 − 28（默认即 1352），所以填 1400 实际是 1372 |
| 禁用 P2P | 只走中转，适合严格 NAT 环境 |
| 允许作为出口节点 | 对应 `enable_exit_node` |
| advanced | 自定义 toml 片段，按**官方字段清单自动归位**：顶层 Config 字段（`listeners`、`exit_nodes`、`socks5_proxy`…）放顶层；`[flags]` 的 FlagsInConfig 字段（`dev_name`、`bind_device`、`default_protocol`…）并入 `[flags]`；含表头的片段（`[[peer]]`、`[acl]`…）原样追加。保存时会用官方 `--check-config` 校验 |

### 与 EasyTier v2.7.2 的字段对应

插件生成的 toml 严格按官方源码的字段位置（`easytier-core/src/config/toml.rs` +
`easytier-proto/proto/common.proto`）：

| 插件行为 | 生成字段 | 官方位置 |
| --- | --- | --- |
| 网络名 / 密钥 | `[network_identity] network_name/network_secret` | Config.network_identity |
| 虚拟 IP | `ipv4 = "10.x.y.z/24"`（不写前缀时补 /24，与官方 32→24 的兜底一致） | Config.ipv4 |
| DHCP | `dhcp = true`（此时不写 ipv4） | Config.dhcp |
| 主机名 | `hostname`（留空则整行省略） | Config.hostname |
| 对等节点 | `[[peer]] uri = "tcp://..."` | Config.peer[].uri |
| SOCKS5 | `socks5_proxy = "socks5://127.0.0.1:port"` | Config.socks5_proxy（**不是** flags） |
| 禁用 P2P / 出口节点 / MTU | `[flags] disable_p2p / enable_exit_node / mtu` | FlagsInConfig |
| 其它开关（dev_name / FEC / socket_mark 等） | `[flags] <key> = <value>` | Flags（v2.7 起未知字段会被拒绝）|

已知官方行为（不是插件 bug，但值得知道）：

* v2.7 起 `[flags]` 里**拼错或未知的键会被 parser 拒绝**（`unknown field`），插件会在生成的 toml 里加一行注释提醒，并由 `--check-config` 拦截；
* `[flags]` 里**类型写错**时插件会在保存时用 `--check-config` 拦截并提示（v2.7.2 实测 `mtu = "1500"` 也能通过 parser 校验，但运行时不保证生效）；
* 同一文件里重复写 `[network_identity]` 之类的表会直接报错，同样会被保存校验拦下。

## 数据与安全

| 路径 | 内容 |
| --- | --- |
| `/home/deck/homebrew/settings/deck-easytier/settings.json` | profile 索引（**不含密钥**）、autostart、watchdog 开关 |
| `/home/deck/homebrew/data/deck-easytier/profiles/<id>.toml` | profile 的 toml 本体（含 `network_secret`，权限 0600） |
| `/home/deck/homebrew/data/deck-easytier/running.toml` | 启动瞬间的渲染副本，`easytier-core -c` 实际读的是它 |
| `/home/deck/homebrew/logs/deck-easytier/core.log` | core 的 stdout/stderr + 看门狗记录（读取时脱敏） |

- 密钥只写入 `.toml` 文件；界面、settings.json、日志都不会出现明文。
- 插件目录里不放任何用户数据 —— Decky 商店更新会 `rm -rf` 插件目录。
- 编辑 `profiles/<id>.toml` 后需要重新启动该 profile 才会生效（运行中的实例用 `running.toml`）。

## 排查

| 现象 | 处理 |
| --- | --- |
| 状态区提示「未找到 core 二进制」 | 重跑 install.sh（不要加 `--skip-binary`），确认 `bin/easytier-core` 存在且可执行 |
| 启动后 IP 一直「获取中…」 | 看面板里的日志；常见是网络名/密钥不对，或对等节点地址不可达 |
| peer 全是 relay（黄色） | 双方 NAT 打不通，可换有公网的对等节点，或接受 relay |
| 面板没出现 | 确认 Decky Loader 版本较新（`@decky/api` API v1），并重启 `plugin_loader.service` |

## 开发

```bash
cd plugin
npm install --registry=https://registry.npmmirror.com
npm run build     # 产出 dist/index.js
```

前端用 React + `@decky/ui` 原生组件（与 DeckyClash / decky-lsfg-vk 一致：PanelSection / PanelSectionRow / Field / ToggleField / TextField / Dropdown / DialogButton / ConfirmModal），组件在 `src/*.tsx`
（`src/index.tsx`）挂进 Decky 的 QAM 面板；后端是 `main.py` + `py_modules/`。

本机调试时可以指向任意二进制：

```bash
export DECKET_CORE_BIN=/path/to/easytier-core
export DECKET_CLI_BIN=/path/to/easytier-cli
```

## 许可证与致谢

BSD-3-Clause（见仓库根目录 LICENSE）。

本项目在实现上参考了 [DeckyClash](https://github.com/chenx-dust/DeckyClash)、
[EasyTier](https://github.com/EasyTier/EasyTier) 与 [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader)；
第三方组件许可证见仓库 docs/third-party-notices.md。
