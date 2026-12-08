import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    // Khi dev: mọi lời gọi /api/... chuyển sang backend ở cổng 3000 (không cần CORS)
    // /socket.io: Socket.IO của CMS (cảnh báo sự cố realtime), cần ws: true để chuyển WebSocket
    proxy: { '/api': 'http://localhost:3000', '/socket.io': { target: 'http://localhost:3000', ws: true } },
  },
})
