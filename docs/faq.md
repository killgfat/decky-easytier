# 常见问题

**Q：装完 Decky 里不显示，或报 “failed to load modules”？**
确认 zip 里含 `package.json`，且 `dist/index.js` 中没有裸 `import "react"`。
从 Release 下载的包已经处理好，通常是装了旧的/手工打包的版本。

**Q：下载 core 一直失败？**
网络访问 GitHub 受限。改用 Release 里的 `decky-easytier-offline.zip`，或手动把
`easytier-core` / `easytier-cli` 放进 `~/homebrew/data/decky-easytier/bin/` 并 `chmod +x`。

**Q：保存配置提示校验失败？**
配置被官方 parser 拒绝了（重复表、非法 IPv4、flags 类型错误等）。按提示修正；
高级项里的多值字段用逗号分隔。

**Q：切换配置后节点列表为空？**
等待打洞完成，或检查 Peer 服务器地址。严格 NAT 下可以换中转节点，或调整「禁用 P2P」等开关。

**Q：按 A 复制节点 IP 没反应？**
Decky 的 webview 有时会拒绝剪贴板权限。插件会退回 `execCommand("copy")`；
若仍失败，toast 会把 IP 原文显示出来，可以手抄。

**Q：开机没有自动连接？**
确认主面板的「开机自动连接」已打开，并且对应 profile 仍在列表里。
Decky Loader 本身需要随系统启动。

**Q：日志在哪里？**
`~/homebrew/logs/decky-easytier/core.log`，面板里没有日志入口时可直接看文件。
