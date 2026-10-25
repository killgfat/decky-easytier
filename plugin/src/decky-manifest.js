// @decky/api 需要读 plugin.json（构建期）。rollup 预设用 externalGlobals 注入，
// vite 这里用别名指向本模块。
import manifest from "../plugin.json";

export default manifest;
