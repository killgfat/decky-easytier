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

## 网络

| 界面 | 字段 | 说明 |
| --- | --- | --- |
| 主机名 | `hostname` | 留空使用设备默认主机名 |
| 设备名 | `dev_name` | TUN 设备名，例如 `deck0` |
| MTU | `mtu` | 留空默认 1380 |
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
