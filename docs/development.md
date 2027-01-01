# 开发

需要 Node.js ≥ 20、Python ≥ 3.11。

## 构建

```bash
cd plugin
npm ci
npm run build        # vite → dist/index.js（单文件 ESM）
```

## 打包

zip 顶层目录必须是 `deck-easytier/`，否则 Decky 无法识别：

```bash
cd ..
rm -rf build && mkdir -p build/deck-easytier
cp -a plugin/plugin.json plugin/main.py plugin/py_modules plugin/dist \
      plugin/package.json plugin/README.md build/deck-easytier/
cp -a LICENSE build/deck-easytier/
mkdir -p build/deck-easytier/docs
cp -a docs/third-party-notices.md docs/licenses build/deck-easytier/docs/
(cd build && zip -r ../decky-easytier.zip deck-easytier)
```

需要内置二进制时，额外复制到 `build/deck-easytier/bin/` 并 `chmod 755`。

## CI

`.github/workflows/build.yml`：push tag `v*` 或手动触发时

1. 构建前端
2. 下载 EasyTier v2.7.2 并校验 SHA256
3. 生成轻量包 `decky-easytier.zip` 和离线包 `decky-easytier-offline.zip`
4. 上传 artifact；tag 时自动创建 Release 并挂上两个 zip

发版：

```bash
git tag v0.1.2 && git push origin v0.1.2
```

## 关键实现说明

- **前端必须映射全局变量**：Decky 的 webview 没有 importmap，react / @decky/ui 通过
  `window.SP_REACT` / `DFL` 注入，构建时用 `rollup-plugin-external-globals` 改写；
  否则加载时报 “failed to load modules”。
- **`package.json` 必须打进 zip**：Decky 只有看到 `type: module` 才按 ESM 加载 `dist/index.js`。
- **二进制不能写插件目录**：插件目录可能属于 root，写入会 `PermissionError 13`；
  统一落到 `DECKY_PLUGIN_RUNTIME_DIR/bin`（已有 `plugin/bin` 时优先复用）。
- **toml 渲染对齐官方字段位置**：顶层 `Config`、`[flags]`（FlagsInConfig）、`[[proxy_network]]` 表数组；
  `relay_network_whitelist` 是逗号字符串而非数组。

## 目录

```
plugin/
├── plugin.json          Decky 清单（flags: ["_root"], api_version 1）
├── main.py              backend 入口 / serverAPI
├── py_modules/
│   ├── decket_store.py      ProfileStore：profile 索引 + toml 渲染 + 校验
│   ├── decket_core.py       CoreController：启停 / 热切换 / 看门狗 / peer 表
│   ├── decket_bootstrap.py  CoreInstaller：二进制检测与下载
│   └── decket_util.py       脱敏 / toml 转义 / 子进程
├── src/                 React + @decky/ui
└── dist/index.js        构建产物
```
