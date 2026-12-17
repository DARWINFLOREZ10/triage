import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // El navegador ve un solo origen: no hace falta abrir CORS en el servidor.
    proxy: {
      "/api": { target: process.env.API_URL ?? "http://127.0.0.1:8000", rewrite: (path) => path.replace(/^\/api/, "") },
    },
  },
});
