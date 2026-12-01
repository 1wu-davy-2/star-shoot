const { request } = require('./api')

/** 是否已登录 */
function isLoggedIn() {
  try {
    return !!wx.getStorageSync('starpick_token')
  } catch (_) {
    return false
  }
}

/** 手机号 + 密码登录，成功后保存 token 与用户信息 */
async function login(phone, password) {
  const data = await request('/api/v1/accounts/auth/login', {
    method: 'POST',
    auth: false,
    data: { phone, password },
  })
  const token = data && (data.access || data.token)
  if (!token) throw { message: '登录返回缺少令牌' }
  try {
    wx.setStorageSync('starpick_token', token)
    wx.setStorageSync('starpick_user', data.user || null)
  } catch (_) {}
  return data
}

/** 退出登录 */
function logout() {
  try {
    wx.removeStorageSync('starpick_token')
    wx.removeStorageSync('starpick_user')
  } catch (_) {}
}

/** 当前用户信息（本地缓存） */
function currentUser() {
  try {
    return wx.getStorageSync('starpick_user') || null
  } catch (_) {
    return null
  }
}

module.exports = { isLoggedIn, login, logout, currentUser }
