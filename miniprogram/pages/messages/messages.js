const { request } = require('../../utils/api')
const { isLoggedIn } = require('../../utils/auth')

Page({
  data: {
    viewState: 'loading',
    conversations: [],
  },

  onLoad() {
    if (!isLoggedIn()) {
      wx.showToast({ title: '请先登录', icon: 'none' })
      setTimeout(() => wx.navigateTo({ url: '/pages/login/login' }), 600)
      return
    }
    this.loadList()
  },

  onShow() {
    if (isLoggedIn() && this.data.viewState !== 'loading') this.loadList()
  },

  onPullDownRefresh() {
    this.loadList().then(() => wx.stopPullDownRefresh())
  },

  async loadList() {
    try {
      const data = await request('/api/v1/chat/conversations')
      const list = Array.isArray(data) ? data : (data && data.items) || []
      const conversations = list.map((c) => ({
        id: c.id,
        peerName: c.peer_name || '星拍用户',
        peerRole: c.peer_role || '',
        lastMessage: c.last_message || '暂无消息',
        unread: c.unread || 0,
        timeText: this.formatTime(c.last_message_at),
        initial: (c.peer_name || '?').slice(0, 1),
      }))
      this.setData({ conversations, viewState: conversations.length ? 'ready' : 'empty' })
    } catch (e) {
      this.setData({ viewState: 'error' })
    }
  },

  formatTime(dt) {
    if (!dt) return ''
    const d = new Date(dt)
    if (isNaN(d.getTime())) return ''
    return `${d.getMonth() + 1}-${d.getDate()}`
  },

  onChatTap(e) {
    wx.navigateTo({ url: `/pages/chat/chat?id=${e.currentTarget.dataset.id}&name=${encodeURIComponent(e.currentTarget.dataset.name)}` })
  },

  handleRetry() { this.loadList() },
})
