import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// در حالت توسعه، /api به بک‌اند FastAPI روی پورت ۸۰۰۰ پروکسی می‌شود.
// در تولید، خروجی dist را خودِ FastAPI سرو می‌کند (backend/app/main.py).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true } },
  },
  build: { outDir: 'dist', chunkSizeWarningLimit: 900 },
})
