import { http } from '../client'

/** 聊天 / 消息模块（后端 apps/chat，前缀 /api/v1/chat/） */
export const chatApi = {
  /** 我的会话列表（含对方信息、最后消息、未读数） */
  getConversations() {
    return http.get('/chat/conversations')
  },

  /** 发起（获取）会话：{peer_id, task_id?} */
  openConversation(data) {
    return http.post('/chat/conversations', data, { skipRetry: true })
  },

  /** 消息列表，params 可传 {after_id} 做增量拉取 */
  getMessages(id, params) {
    return http.get(`/chat/conversations/${id}/messages`, params)
  },

  /** 发送消息 */
  sendMessage(id, content) {
    return http.post(`/chat/conversations/${id}/messages/send`, { content }, { skipRetry: true })
  },

  /** 标记会话已读 */
  markRead(id) {
    return http.post(`/chat/conversations/${id}/read`, {}, { skipRetry: true })
  },

  /** 全部未读数（消息 tab 徽标） */
  getUnreadCount() {
    return http.get('/chat/unread-count')
  },
}

export default chatApi
