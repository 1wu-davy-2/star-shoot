import { http, setAccessToken, setRefreshToken, clearTokens } from '../client'

/**
 * 认证模块
 * 后端 config/urls.py 将 accounts 应用挂载在 /api/v1/accounts/，
 * 因此 client.js 的 baseURL 为 /api/v1 时，实际相对路径需带 /accounts 前缀。
 * refresh 由 client.js 统一处理，完整路径 /api/v1/accounts/auth/refresh。
 */
const AUTH = '/accounts/auth'

export const authApi = {
  /** 手机号 + 验证码注册 */
  register(data) {
    return http.post(`${AUTH}/register`, data)
  },

  /** 手机号 + 密码 / 验证码登录 */
  login(data) {
    return http.post(`${AUTH}/login`, data)
  },

  /** 发送短信验证码（后端仅接收 phone） */
  sendSms(phone) {
    return http.post(`${AUTH}/sms/send`, { phone })
  },

  /** 发送邮箱验证码（注册用；DEBUG 下返回 code 便于联调） */
  sendEmailCode(email) {
    return http.post(`${AUTH}/email/send`, { email })
  },

  /** 主动续期（一般由 client.js 在 401 时自动调用） */
  refresh() {
    return http.refresh()
  },

  /** 退出登录：清本地 token；后续可对接后端注销接口清 httpOnly cookie */
  logout() {
    clearTokens()
    return Promise.resolve()
  },

  /** 从登录/注册响应中落地会话 token（临时 localStorage 方案） */
  saveSession(data = {}) {
    const access = data.access || data.access_token || data.token
    const refresh = data.refresh || data.refresh_token
    if (access) setAccessToken(access)
    if (refresh) setRefreshToken(refresh)
  },
}

export default authApi
