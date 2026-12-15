import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev: the browser talks to :5173 and Vite forwards /api to FastAPI, so no CORS fuss.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
