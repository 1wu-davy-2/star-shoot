import { http } from '../client'

/**
 * 运营支撑模块（ops 应用挂载于 /api/v1/ops/）
 *
 * - 公告：管理端可读写，移动端只读生效公告
 * - 审计日志：管理端只读查询
 *
 * 说明：该域由后端并行开发提供，部分接口的查询参数与返回结构可能微调，
 * 页面层已做防御式解析（兼容数组 / items / results / count / total）。
 */
const OPS = '/ops'

export const opsApi = {
  /**
   * 公告列表
   * @param {{ all?: number|string, is_active?: 0|1, page?: number, page_size?: number, level?: string }} params
   *        all=1（仅管理员生效，优先于 is_active）显式声明「含停用」的全量；
   *        不传 all / is_active 时管理员默认也是全量，非管理员强制 is_active=true。
   *        返回分页对象 { items, total, page, page_size, has_more }
   */
  getNotices(params) {
    return http.get(`${OPS}/notices`, params)
  },

  /** 发布公告 */
  createNotice(data) {
    return http.post(`${OPS}/notices`, data, { skipRetry: true })
  },

  /** 编辑公告（后端支持部分字段，传 is_active 即可停用 / 启用） */
  updateNotice(id, data) {
    return http.put(`${OPS}/notices/${id}`, data, { skipRetry: true })
  },

  /** 删除公告（后端为软删除：置 is_active=false 并写入审计） */
  deleteNotice(id) {
    return http.delete(`${OPS}/notices/${id}`, { skipRetry: true })
  },

  /**
   * 修改日志（审计日志）查询
   * @param {{ target_type?: string, action?: string, keyword?: string,
   *           date_from?: string, date_to?: string, page?: number, page_size?: number }} params
   */
  getAuditLogs(params) {
    return http.get(`${OPS}/audit-logs`, params)
  },
}

export default opsApi
