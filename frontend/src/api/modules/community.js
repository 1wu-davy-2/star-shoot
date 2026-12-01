import { http } from '../client'

/** 社区内容模块 */
export const communityApi = {
  /** 信息流：channel（推荐/最新/品类圈子）、cursor 分页 */
  getPosts(params) {
    return http.get('/community/posts', params)
  },

  /** 帖子详情 */
  getPostDetail(id) {
    return http.get(`/community/posts/${id}`)
  },

  /** 发帖；data 带 order_id 时关联订单自动同步 */
  createPost(data) {
    return http.post('/community/posts', data, { skipRetry: true })
  },

  /** 点赞 / 取消点赞 */
  likePost(id) {
    return http.post(`/community/posts/${id}/like`, {}, { skipRetry: true })
  },

  /** 评论列表（顶层评论，附带 replies 楼中楼） */
  getComments(id, params) {
    return http.get(`/community/posts/${id}/comments`, params)
  },

  /** 评论（支持 parent_id 楼中楼） */
  commentPost(id, data) {
    return http.post(`/community/posts/${id}/comments`, data, { skipRetry: true })
  },

  // ---------- 平台公告（ops 域，公开读） ----------
  /** 公告列表：兼容 {items|results|...} 与纯数组 */
  getNotices(params) {
    return http.get('/ops/notices', params)
  },

  /** 公告详情 */
  getNoticeDetail(id) {
    return http.get(`/ops/notices/${id}`)
  },
}

export default communityApi
