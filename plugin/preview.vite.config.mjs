import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import { svelte } from "@sveltejs/vite-plugin-svelte";

// 本地 UI 渲染检查专用（不参与插件打包）。
// 输出 IIFE：jsdom 不支持 <script type="module">，IIFE 可以直接 eval 进 jsdom。
const previewRoot = fileURLToPath(new URL("../tools/preview/", import.meta.url));
const mockApi = fileURLToPath(new URL("../tools/preview/decky-api-mock.js", import.meta.url));

export default defineConfig({
  root: previewRoot,
  plugins: [svelte({ compilerOptions: { css: "injected" } })],
  resolve: {
    alias: { "@decky/api": mockApi },
  },
  build: {
    outDir: "/tmp/ui-preview",
    emptyOutDir: true,
    target: "es2020",
    minify: false,
    lib: {
      entry: fileURLToPath(new URL("../tools/preview/main.js", import.meta.url)),
      formats: ["iife"],
      name: "DecketPreview",
      fileName: () => "preview.js",
    },
  },
});
