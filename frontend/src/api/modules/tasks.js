import { http } from '../client'

/** 任务 / 报名 / 订单模块（tasks 应用挂载于 /api/v1/tasks/） */
const TASKS = '/tasks'

export const tasksApi = {
  /** 任务类目字典（公开）：[{ value, label }] */
  getCategories() {
    return http.get(`${TASKS}/categories`)
  },

  /** 商家发布任务（含拍摄要求配置） */
  createTask(data) {
    return http.post(`${TASKS}/tasks`, data, { skipRetry: true })
  },

  /** 报名前置资料校验（accounts 域）：{ ready, missing:[profile|photos|address] } */
  getReadiness() {
    return http.get('/accounts/me/readiness')
  },

  /** 任务大厅：category、sort、keyword 等筛选 */
  getTasks(params) {
    return http.get(`${TASKS}/tasks`, params)
  },

  /** 任务详情 */
  getTaskDetail(id) {
    return http.get(`${TASKS}/tasks/${id}`)
  },

  /** 报名接单（校验等级与每日上限） */
  applyTask(id, data) {
    return http.post(`${TASKS}/tasks/${id}/apply`, data, { skipRetry: true })
  },

  /** 我的任务：按 status 筛选 */
  getOrders(params) {
    return http.get(`${TASKS}/orders`, params)
  },

  /** 我的报名（达人视角）：未派单的报名也在这里 */
  getApplications(params) {
    return http.get(`${TASKS}/applications`, { view: 'talent', ...(params || {}) })
  },

  /** 订单详情 */
  getOrderDetail(id) {
    return http.get(`${TASKS}/orders/${id}`)
  },

  /** 达人开始拍摄：shipped -> shooting */
  startShooting(id) {
    return http.post(`${TASKS}/orders/${id}/start-shooting`, {}, { skipRetry: true })
  },

  /** 上传素材（图片/视频），返回 {id,url,type,mime,...} */
  uploadAsset(file, kind = 'submission') {
    const form = new FormData()
    form.append('file', file)
    form.append('kind', kind)
    return http.post(`${TASKS}/uploads`, form, { skipRetry: true })
  },

  /** 商家发货：selected -> shipped */
  shipOrder(id, data) {
    return http.post(`${TASKS}/orders/${id}/ship`, data, { skipRetry: true })
  },

  /** 提交成片，触发审核 */
  submitOrder(id, data) {
    return http.post(`${TASKS}/orders/${id}/submit`, data, { skipRetry: true })
  },

  /** 填写寄回单号（后端端点为 mark-returned） */
  returnOrder(id, data) {
    return http.post(`${TASKS}/orders/${id}/mark-returned`, data, { skipRetry: true })
  },
}

export default tasksApi
