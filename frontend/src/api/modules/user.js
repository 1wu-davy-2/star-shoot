import { http } from '../client'

/** 用户 / 实名 / 等级模块（accounts 应用挂载于 /api/v1/accounts/） */
const ACCOUNTS = '/accounts'
const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

/**
 * 后端图片地址为相对路径（如 /api/v1/accounts/avatars/12），
 * 这里统一拼成可直接用于 <img src> 的地址；绝对地址原样返回。
 */
export function mediaUrl(url) {
  if (!url) return ''
  if (/^(https?:|data:|blob:)/i.test(url)) return url
  const path = url.startsWith('/') ? url : `/${url}`
  if (!/^https?:/i.test(API_BASE)) return path
  try {
    return new URL(path, API_BASE).origin + path
  } catch (e) {
    return path
  }
}

export const userApi = {
  /** 当前用户信息、等级、完成单量 */
  getMe() {
    return http.get(`${ACCOUNTS}/me`)
  },

  /** 查看他人公开主页（昵称/头像/等级/加入时间/近期分享/最近报名） */
  getPublicUser(userId) {
    return http.get(`${ACCOUNTS}/users/${userId}`)
  },

  /** 提交支付宝真实姓名与账号（提现前必须完成；不再收集身份证号） */
  updateAlipay(data) {
    return http.put(`${ACCOUNTS}/me/alipay`, data)
  },

  /** 实名状态查询：返回 status（unbound/pending/verified/rejected），后端新增后启用 */
  getAlipay() {
    return http.get(`${ACCOUNTS}/me/alipay`)
  },

  /** 更新达人资料（昵称、头像、性别、城市等） */
  updateProfile(data) {
    return http.put(`${ACCOUNTS}/me`, data)
  },

  /** 1-9 级规则与当前进度 */
  getLevels() {
    return http.get(`${ACCOUNTS}/levels`)
  },

  // ---------- 资料完善（身高/体重/三围/用户类型） ----------
  /** 资料详情，含 completed / missing */
  getProfileDetail() {
    return http.get(`${ACCOUNTS}/me/profile`)
  },

  /** 保存资料详情 */
  updateProfileDetail(data) {
    return http.put(`${ACCOUNTS}/me/profile`, data)
  },

  /** 资料/照片/地址完备性检查 */
  getReadiness() {
    return http.get(`${ACCOUNTS}/me/readiness`)
  },

  // ---------- 日常照片 ----------
  /** 已上传照片列表 */
  getPhotos() {
    return http.get(`${ACCOUNTS}/me/photos`)
  },

  /** 上传单张照片（multipart file） */
  uploadPhoto(file) {
    const form = new FormData()
    form.append('file', file)
    return http.post(`${ACCOUNTS}/me/photos`, form)
  },

  /** 删除照片 */
  deletePhoto(id) {
    return http.delete(`${ACCOUNTS}/me/photos/${id}`)
  },

  /** 更新头像（multipart file） */
  uploadAvatar(file) {
    const form = new FormData()
    form.append('file', file)
    return http.put(`${ACCOUNTS}/me/avatar`, form)
  },

  // ---------- 收货地址 ----------
  getAddress() {
    return http.get(`${ACCOUNTS}/me/address`)
  },

  /** 保存收货地址 */
  updateAddress(data) {
    return http.put(`${ACCOUNTS}/me/address`, data)
  },
}

export default userApi
