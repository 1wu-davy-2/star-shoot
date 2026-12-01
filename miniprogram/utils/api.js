/**
 * 星拍小程序 API 客户端
 * 对接现有 Django 后端（/api/v1/），JWT 存于本地 Storage。
 * 真机访问需把 BASE_URL 改为局域网可达地址或线上域名，
 * 并在后端 ALLOWED_HOSTS 中加入该 host。
 */

const DEFAULT_BASE = 'http://192.168.189.211:8188'

function getBaseUrl() {
  try {
    const custom = wx.getStorageSync('starpick_api_base')
    if (custom) return String(custom).replace(/\/$/, '')
  } catch (_) {}
  return DEFAULT_BASE
}

function getToken() {
  try {
    return wx.getStorageSync('starpick_token') || ''
  } catch (_) {
    return ''
  }
}

function toastError(message) {
  wx.showToast({ title: message || '请求失败', icon: 'none' })
}

/**
 * 统一请求：自动附加 Authorization；401 时清除令牌并提示重新登录。
 * @param {string} path 以 /api/v1/ 开头的路径
 * @param {object} options {method, data, auth}
 */
function request(path, options = {}) {
  const { method = 'GET', data, auth = true } = options
  const header = { 'Content-Type': 'application/json' }
  const token = getToken()
  if (auth && token) header['Authorization'] = `Bearer ${token}`

  return new Promise((resolve, reject) => {
    wx.request({
      url: getBaseUrl() + path,
      method,
      data: data || {},
      header,
      timeout: 15000,
      success(res) {
        const status = res.statusCode
        const body = res.data || {}
        if (status === 401 && auth) {
          try { wx.removeStorageSync('starpick_token') } catch (_) {}
          toastError('登录已过期，请重新登录')
        }
        if (status >= 200 && status < 300 && body.code === 0) {
          resolve(body.data)
          return
        }
        const message = body.message || `请求失败(${status})`
        if (status >= 500) toastError(message)
        reject({ status, code: body.code, message, data: body.data })
      },
      fail(err) {
        toastError('网络异常，请检查连接')
        reject({ status: 0, message: '网络异常', raw: err })
      },
    })
  })
}

/** 上传文件（成片 / 参考图），返回 {id,url,type} */
function uploadFile(filePath, kind = 'submission') {
  const token = getToken()
  return new Promise((resolve, reject) => {
    wx.uploadFile({
      url: getBaseUrl() + '/api/v1/tasks/uploads',
      filePath,
      name: 'file',
      formData: { kind },
      header: token ? { Authorization: `Bearer ${token}` } : {},
      success(res) {
        let body = {}
        try { body = JSON.parse(res.data) } catch (_) {}
        if (res.statusCode >= 200 && res.statusCode < 300 && body.code === 0) {
          resolve(body.data)
        } else {
          toastError(body.message || '上传失败')
          reject({ message: body.message || '上传失败' })
        }
      },
      fail(err) {
        toastError('上传失败，请重试')
        reject(err)
      },
    })
  })
}

module.exports = {
  request,
  uploadFile,
  getBaseUrl,
  getToken,
  BASE_URL: DEFAULT_BASE,
}
