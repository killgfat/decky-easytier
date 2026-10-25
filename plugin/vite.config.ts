import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import externalGlobals from "rollup-plugin-external-globals";

const manifestShim = fileURLToPath(new URL("./src/decky-manifest.js", import.meta.url));

// Decky 的 webview 没有 importmap：react / @decky/ui 由 loader 以全局变量提供
// （window.SP_REACT / SP_REACTDOM / DFL）。必须像官方模板一样改写成全局引用，
// 否则插件加载时会报 "failed to load modules"。
export default defineConfig({
  resolve: {
    alias: { "@decky/manifest": manifestShim },
  },
  esbuild: {
    jsx: "transform",
    jsxFactory: "React.createElement",
    jsxFragment: "React.Fragment",
  },
  build: {
    target: "es2020",
    outDir: "dist",
    emptyOutDir: true,
    sourcemap: false,
    minify: "esbuild",
    assetsInlineLimit: 200000, // 图标内联进单文件 ESM
    lib: {
      entry: "src/index.tsx",
      formats: ["es"],
      fileName: () => "index.js",
    },
    rollupOptions: {
      external: ["react", "react/jsx-runtime", "react-dom", "@decky/ui"],
      plugins: [
        externalGlobals({
          react: "SP_REACT",
          "react/jsx-runtime": "SP_JSX",
          "react-dom": "SP_REACTDOM",
          "@decky/ui": "DFL",
        }),
      ],
    },
  },
  define: {
    "process.env.NODE_ENV": JSON.stringify("production"),
  },
});
