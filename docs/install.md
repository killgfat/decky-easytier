# 安装

## 方式一：离线包（推荐）

从 [Releases](https://github.com/killgfat/decky-easytier/releases) 下载 `decky-easytier-offline.zip`，
它已经内置 `easytier-core` / `easytier-cli`（v2.6.4），安装后无需联网下载。

1. Decky Loader → 设置 → 打开 **Developer mode**
2. **Install Plugin from zip** → 选择 `decky-easytier-offline.zip`
3. 打开 QAM，出现 **Decky Easytier** 面板即可

## 方式二：轻量包 + 运行时下载

安装不含二进制的 zip 后，插件首次启动会检测二进制；缺失时自动从官方 Release 下载 v2.6.4
（SHA256 校验、多个镜像回退，失败可在面板里重试）。

> 二进制会写到 `$DECKY_PLUGIN_RUNTIME_DIR/bin/`（`~/homebrew/data/decky-easytier/bin`），
> 不写插件目录——Decky 商店更新会清空插件目录。

如果设备访问 GitHub 受限，也可以手动把两个二进制放进上述目录并 `chmod +x`。

## 升级

直接用新 zip 覆盖安装即可。用户数据（配置、密钥、日志）不会丢。

## 卸载

Decky 设置里卸载插件。用户数据保留在：

```
~/homebrew/settings/decky-easytier/settings.json   profile 索引（不含密钥）
~/homebrew/data/decky-easytier/profiles/*.toml    profile 配置（含 network_secret，权限 0600）
~/homebrew/logs/decky-easytier/core.log           core 日志（读取时脱敏）
```

需要彻底清理时手动删除这三个目录。
