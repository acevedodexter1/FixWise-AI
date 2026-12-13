import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  base: "/static/react/",
  build: {
    outDir: "static/react",
    emptyOutDir: true,
    rollupOptions: {
      input: "frontend/main.jsx",
      output: {
        entryFileNames: "app.js",
        chunkFileNames: "chunks/[name].js",
        assetFileNames: (asset) => asset.name?.endsWith(".css") ? "app.css" : "assets/[name][extname]",
      },
    },
  },
});