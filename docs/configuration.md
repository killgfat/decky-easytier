# 配置

编辑配置页的「高级设置」按 EasyTier 官方 GUI 提供结构化选项，不需要手写 TOML。

## 开关（FlagsInConfig）

| 界面 | 字段 | 说明 |
| --- | --- | --- |
| 禁用 P2P | `disable_p2p` | 只走中转，适合严格 NAT |
| 仅 P2P | `p2p_only` | 不经过中转 |
| 作为出口节点 | `enable_exit_node` | 允许其他设备经本机访问外网 |
| 延迟优先 | `latency_first` | 优先选低延迟路径 |
| 多线程 | `multi_thread` | 多线程转发 |
| 不创建 TUN | `no_tun` | 只做三层转发，不接管系统路由 |
| 私有模式 | `private_mode` | 不参与公共网络发现 |
| 转发所有 Peer RPC | `relay_all_peer_rpc` | 中转 peer 的 RPC |
| 优先对等中转 | `prefer_peer_relay` | 优先使用已有对等节点中转（v2.7） |
| UDP 前向纠错 (FEC) | `enable_udp_fec` | 丢包链路补充修复包，两端需同时支持（v2.7） |

## 网络

| 界面 | 字段 | 说明 |
| --- | --- | --- |
| 主机名 | `hostname` | 留空使用设备默认主机名 |
| 设备名 | `dev_name` | TUN 设备名，例如 `deck0` |
| MTU | `mtu` | 留空默认 1380（v2.7.2 实测 TUN 实际 MTU = 设定值 − 28，默认 1352） |
| SOCKS5 端口 | `socks5_proxy` | 设置后监听 `socks5://127.0.0.1:<port>` |
| 接收限速 | `instance_recv_bps_limit` | 单位 bps，0 或留空表示不限制 |

## 代理与路由

多值字段用逗号分隔。

| 界面 | TOML 位置 | 示例 |
| --- | --- | --- |
| 子网代理 | `[[proxy_network]]` 的 `cidr` | `10.0.0.0/24, 192.168.1.0/24` |
| 监听器 | `listeners` | `tcp://0.0.0.0:11010` |
| 出口节点 | `exit_nodes` | `10.144.0.9` |
| 中转白名单 | `[flags] relay_network_whitelist` | `home,office` |
| 手动路由 | `routes` | `10.9.0.0/16` |
| 映射监听 | `mapped_listeners` | `tcp://0.0.0.0:12345` |

## EasyTier v2.7 新增能力

- **DERP 组网**：Peer 服务器里可以直接填 `derp://host`；要求 `network_secret` 至少 16 字节（UTF-8）
  且包含大写/小写/数字/符号中至少两类，插件生成的配置会自动启用安全模式。需要固定密钥时可在 advanced
  里补 `[secure_mode]`（`local_private_key` / `local_public_key`）；`--derp-map` 启动参数目前未在面板暴露。
  密码不满足要求时官方 `--check-config` 会直接拒绝并提示原因。
- **更多 Flags**：`socket_mark`、`enable_udp_fec_kcp`、`enable_udp_fec_quic`、`data_compress_algo = "lzo"`
  等可在 advanced 的顶层/`[flags]` 片段里直接写，插件会按官方字段清单自动归位。
- **更多顶层字段**：`dhcpv6`、`tcp_stun_servers`、`dns`、`managed_credentials`、`port_forward[].comment`
  都按顶层/表结构追加；`[dns]` 等带表头的片段原样追加即可。
- **未知字段会被拒绝**：v2.7 起 `[flags]` 里拼错或未支持的键不再静默忽略，保存时 `--check-config`
  会报 `unknown field` 并拒绝写入。

## 保存时发生什么

1. 按官方字段位置渲染 TOML（顶层 `Config`、`[network_identity]`、`[[peer]]`、`[flags]`、`[[proxy_network]]`）
2. 调用 `easytier-core -c <toml> --check-config` 校验
3. 通过后写入 `~/homebrew/data/decky-easytier/profiles/<id>.toml`（权限 0600）
4. 非法配置会被拒绝，并在面板里提示原因（重复表、非法 IPv4、flags 类型错误等）

## 示例

```toml
instance_name = "home-lan"
dhcp = false
ipv4 = "10.144.0.5/24"
listeners = ["tcp://0.0.0.0:11010"]
exit_nodes = ["10.144.0.9"]

[network_identity]
network_name = "home-lan"
network_secret = "******"

[[peer]]
uri = "udp://public.easytier.top:11010"

[[proxy_network]]
cidr = "192.168.1.0/24"

[flags]
latency_first = true
multi_thread = true
dev_name = "deck0"
```

> 真实密钥只会出现在你的 `profiles/*.toml` 里，请勿分享该文件。
