import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    // Khi dev: mọi lời gọi /api/... chuyển sang backend ở cổng 3000 (không cần CORS)
    proxy: { '/api': 'http://localhost:3000' },
  },
})
