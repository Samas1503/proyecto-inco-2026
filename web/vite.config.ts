import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// El frontend llama a la API en `VITE_API_URL` (default "/api").
// En dev, /api se proxifica al backend FastAPI local reescribiendo el prefijo:
//   /api/consultar -> http://localhost:8000/consultar
// En producción con deploy separado: VITE_API_URL=https://api.ejemplo.com
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
