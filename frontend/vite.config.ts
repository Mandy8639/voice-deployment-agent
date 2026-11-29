import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // Relative base so the built demo works from GitHub Pages (/docs) and
  // from any static host without a server-side rewrite.
  base: "./",
  server: {
    // `npm run dev` proxies API calls to the FastAPI backend.
    proxy: { "/api": "http://localhost:8000" },
  },
});
