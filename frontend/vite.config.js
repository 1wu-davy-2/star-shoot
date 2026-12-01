import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

/**
 * 开发期把 /api 代理到 Django DRF。
 *
 * 可通过环境变量覆盖（便于同机多实例 / 多端口联调）：
 *   VITE_PORT        dev server 端口（默认 8173）
 *   VITE_CACHE_DIR   缓存目录（多实例并行时各用一个，避免 .vite 锁冲突）
 *   VITE_API_TARGET  后端地址（默认 http://127.0.0.1:8188）
 *   VITE_API_BASE_URL 前端请求前缀（默认 /api/v1）
 *
 * 例：VITE_PORT=8174 VITE_CACHE_DIR=.vite-8174 npm run dev
 */
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const apiBase = process.env.VITE_API_BASE_URL || env.VITE_API_BASE_URL || '/api/v1'
  const apiTarget = process.env.VITE_API_TARGET || env.VITE_API_TARGET || 'http://127.0.0.1:8188'
  const port = Number(process.env.VITE_PORT || env.VITE_PORT || 8173)
  const cacheDir = process.env.VITE_CACHE_DIR || env.VITE_CACHE_DIR || 'node_modules/.vite'

  return {
    plugins: [vue()],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    cacheDir,
    server: {
      port,
      host: '127.0.0.1',
      // 端口被占用时直接失败，避免悄悄换端口导致三端端口对不上
      strictPort: true,
      proxy: {
        '/api': {
          target: apiTarget,
          changeOrigin: true,
          // VITE_API_BASE_URL 已含 /api/v1 前缀时无需再改写路径。
        },
      },
    },
    define: {
      __API_BASE_URL__: JSON.stringify(apiBase),
    },
  }
})
