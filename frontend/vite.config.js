import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In development the API is the FastAPI server on :8000 (cookies work because requests go through the proxy).
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { '/api': 'http://127.0.0.1:8000' } },
  preview: { port: 5173, proxy: { '/api': 'http://127.0.0.1:8000' } },
  build: { outDir: 'dist', emptyOutDir: true },
})
