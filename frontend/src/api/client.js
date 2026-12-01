import axios from 'axios'

/**
 * 星拍前端 · Axios 统一封装
 *
 * 【Token 存储设计说明（重要）】
 * 理想方案：access token 存内存，refresh token 由后端 Set-Cookie 写入 httpOnly + Secure + SameSite Cookie，
 *          前端无法读取 refresh token，刷新页面时通过 /accounts/auth/refresh 静默续期；
 *          这样 XSS 无法窃取 refresh token。
 * 当前临时方案：access token / refresh token 均存 localStorage（代码中的 MEMORY / localStorage 双写），
 *          仅用于联调打通流程，存在 XSS 窃取风险。**待后端 cookie 方案就绪后必须改造：**
 *          1) 去掉 localStorage 读写，仅保留内存变量；
 *          2) refresh 请求不再传 body，依赖浏览器自动携带 httpOnly cookie（withCredentials: true）；
 *          3) logout 时调用后端清 cookie 接口。
 */
const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'
const REFRESH_URL = '/api/v1/accounts/auth/refresh'
const LOGIN_PATH = '/m/login'
const MAX_RETRY = 3

const TOKEN_KEY = 'starpick_access_token'
const REFRESH_KEY = 'starpick_refresh_token'

// 内存中的 access token（页面刷新后为空，靠 refresh token 静默恢复）
let memoryToken = null
let memoryRefreshToken = null

try {
  memoryToken = localStorage.getItem(TOKEN_KEY) || null
  memoryRefreshToken = localStorage.getItem(REFRESH_KEY) || null
} catch (e) {
  // localStorage 被禁用时忽略，退化为纯内存存储
}

export function setAccessToken(token) {
  memoryToken = token || null
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch (e) { /* noop */ }
}

export function getAccessToken() {
  return memoryToken
}

export function setRefreshToken(token) {
  memoryRefreshToken = token || null
  try {
    if (token) localStorage.setItem(REFRESH_KEY, token)
    else localStorage.removeItem(REFRESH_KEY)
  } catch (e) { /* noop */ }
}

export function clearTokens() {
  setAccessToken(null)
  setRefreshToken(null)
}

function notify(message) {
  if (typeof window === 'undefined') return
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

function redirectToLogin() {
  if (typeof window === 'undefined') return
  window.dispatchEvent(new CustomEvent('auth:logout'))
  if (window.location.pathname !== LOGIN_PATH) {
    window.location.replace(LOGIN_PATH)
  }
}

function normalizeError(error) {
  const status = error.response?.status
  const body = error.response?.data
  const message = body?.message || body?.detail || error.message || '请求失败'
  const err = new Error(message)
  err.status = status
  err.code = body?.code
  err.response = error.response
  err.config = error.config
  return err
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

// refresh 使用独立实例，避免再次进入下面的响应拦截器造成递归
const refreshClient = axios.create({
  baseURL: '',
  timeout: 10000,
  withCredentials: true, // 为未来的 httpOnly cookie 方案预留
})

let isRefreshing = false
let failedQueue = []

function processQueue(error, token) {
  failedQueue.forEach((p) => (error ? p.reject(error) : p.resolve(token)))
  failedQueue = []
}

async function refreshAccessToken() {
  const payload = memoryRefreshToken ? { refresh: memoryRefreshToken } : {}
  const res = await refreshClient.post(REFRESH_URL, payload)
  const body = res.data
  const data = body && typeof body === 'object' && 'code' in body ? body.data : body
  const token = data?.access || data?.access_token || data?.token
  if (!token) throw new Error('登录状态续期失败，请重新登录')
  setAccessToken(token)
  if (data?.refresh || data?.refresh_token) {
    setRefreshToken(data.refresh || data.refresh_token)
  }
  return token
}

const client = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
  withCredentials: true,
})

// ---------- 请求拦截：自动附带 JWT ----------
client.interceptors.request.use((config) => {
  if (memoryToken) {
    config.headers = config.headers || {}
    config.headers.Authorization = `Bearer ${memoryToken}`
  }
  return config
}, (error) => Promise.reject(error))

// ---------- 响应拦截：统一解包 / 续期 / 重试 ----------
client.interceptors.response.use(
  (response) => {
    const body = response.data

    // 文件流等非统一格式响应原样返回
    if (!body || typeof body !== 'object' || !('code' in body)) return body

    // 统一业务成功码：0 或 200
    if (body.code === 0 || body.code === 200) return body.data

    // 后端鉴权失败一律返回 HTTP 401（code 可为数字或字符串），
    // 由下方 onRejected 统一走 refresh；业务码错误在此直接抛出。
    const err = new Error(body.message || '请求失败')
    err.code = body.code
    err.status = response.status
    err.response = response
    err.config = response.config
    err.isBusinessError = true
    return Promise.reject(err)
  },
  async (error) => {
    const originalRequest = error.config
    if (!originalRequest) return Promise.reject(normalizeError(error))

    // 无响应：网络断开 / 请求超时 / CORS 失败 -> 离线提示，不做 5xx 重试
    if (!error.response) {
      const offline = typeof navigator !== 'undefined' && navigator.onLine === false
      const msg = offline ? '网络已断开，请检查网络后重试' : '网络连接失败，请稍后重试'
      notify(msg)
      const err = new Error(msg)
      err.offline = true
      err.config = originalRequest
      return Promise.reject(err)
    }

    const status = error.response.status
    const url = originalRequest.url || ''

    // ---------- 401：自动 refresh 并重放原请求 ----------
    if (status === 401 && !url.includes('/auth/refresh') && !originalRequest._retried) {
      originalRequest._retried = true

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({
            resolve: (token) => {
              originalRequest.headers.Authorization = `Bearer ${token}`
              resolve(client(originalRequest))
            },
            reject,
          })
        })
      }

      isRefreshing = true
      try {
        const newToken = await refreshAccessToken()
        processQueue(null, newToken)
        originalRequest.headers.Authorization = `Bearer ${newToken}`
        return await client(originalRequest)
      } catch (refreshError) {
        processQueue(refreshError, null)
        clearTokens()
        redirectToLogin()
        notify('登录已失效，请重新登录')
        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }

    // 4xx：业务/参数错误，不重试
    if (status >= 400 && status < 500) {
      return Promise.reject(normalizeError(error))
    }

    // 5xx：最多 3 次指数退避（500ms → 1000ms → 2000ms）
    if (status >= 500) {
      originalRequest._retryCount = originalRequest._retryCount || 0
      if (!originalRequest.skipRetry && originalRequest._retryCount < MAX_RETRY) {
        originalRequest._retryCount += 1
        await sleep(500 * 2 ** (originalRequest._retryCount - 1))
        return client(originalRequest)
      }
    }

    return Promise.reject(normalizeError(error))
  }
)

export const http = {
  get(url, params, config = {}) {
    return client.get(url, { params, ...config })
  },
  post(url, data, config = {}) {
    return client.post(url, data, config)
  },
  put(url, data, config = {}) {
    return client.put(url, data, config)
  },
  patch(url, data, config = {}) {
    return client.patch(url, data, config)
  },
  delete(url, config = {}) {
    return client.delete(url, config)
  },
  refresh() {
    return refreshAccessToken()
  },
}

export default client
