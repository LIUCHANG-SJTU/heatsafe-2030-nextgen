import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "VITE_");
  return {
    build: {
      rollupOptions: {
        output: {
          // maplibre-gl is the one >500 kB dependency (BSD vendor code);
          // isolating it keeps it cacheable across releases instead of
          // inflating the application chunk. 业务代码与地图库分离缓存。
          manualChunks: { maplibre: ["maplibre-gl"] },
        },
      },
    },
    plugins: [
      react(),
      {
        name: "copy-offline-fixtures",
        // fixtures live outside public/ so the online build does not ship
        // them; the offline demo build (VITE_USE_FIXTURE) needs them served.
        apply: () => process.env.VITE_USE_FIXTURE === "true",
        async closeBundle() {
          // fixtures sit outside public/ so the online build omits them;
          // the offline build must ship them. node builtins are imported
          // lazily so this config type-checks without @types/node.
          const fs = await import("node:fs");
          const path = await import("node:path");
          fs.cpSync(path.resolve("fixtures"), path.resolve("dist/fixtures"), { recursive: true });
        },
      },
    ],
    server: {
      port: 5173,
      proxy: { "/api": env.VITE_DEV_API_PROXY_TARGET || "http://127.0.0.1:8000" },
    },
  };
});
