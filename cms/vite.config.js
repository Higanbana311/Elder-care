import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    // Khi dev: mọi lời gọi /api/... chuyển sang backend ở cổng 3000 (không cần CORS)
    // /socket.io: Socket.IO của CMS (cảnh báo sự cố realtime), cần ws: true để chuyển WebSocket
    // /live: xem camera trực tiếp (backend chuyển tiếp sang MediaMTX — FR-41)
    proxy: {
      '/api': 'http://localhost:3000',
      '/live': 'http://localhost:3000',
      '/socket.io': { target: 'http://localhost:3000', ws: true },
    },
  },
  // Chạy trên PC nhóm qua Tailscale: mở bằng tên http://eldercare hoặc *.ts.net (Vite mặc định chặn tên miền lạ → 403)
  preview: { allowedHosts: ['eldercare', '.ts.net'] },
})
