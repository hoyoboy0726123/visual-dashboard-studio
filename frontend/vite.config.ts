import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// 前端於 5173，API 代理到後端 8000
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // 明確用 IPv4，避免 Windows 上 localhost 解析為 IPv6(::1) 與 uvicorn(127.0.0.1) 不匹配
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
