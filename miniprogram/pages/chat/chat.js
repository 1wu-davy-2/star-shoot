const { request } = require('../../utils/api')

Page({
  data: {
    id: '',
    peerName: '沟通中',
    messages: [],
    draft: '',
    scrollToMessage: '',
  },

  onLoad(options) {
    this.setData({
      id: options.id || '',
      peerName: options.name ? decodeURIComponent(options.name) : '沟通中',
    })
    wx.setNavigationBarTitle({ title: this.data.peerName })
    this.loadMessages()
    this.markRead()
    this.pollTimer = setInterval(() => this.pollNew(), 4000)
  },

  onUnload() {
    if (this.pollTimer) clearInterval(this.pollTimer)
  },

  async loadMessages() {
    try {
      const data = await request(`/api/v1/chat/conversations/${this.data.id}/messages`)
      const list = Array.isArray(data) ? data : (data && data.items) || []
      const messages = list.map((m) => ({
        id: m.id,
        content: m.content,
        mine: !!m.mine,
        timeText: this.formatTime(m.created_at),
      }))
      this.setData({ messages, lastId: messages.length ? messages[messages.length - 1].id : 0 })
      this.scrollBottom()
    } catch (e) {
      wx.showToast({ title: '消息加载失败', icon: 'none' })
    }
  },

  async pollNew() {
    try {
      const params = this.data.lastId ? { after_id: this.data.lastId } : {}
      const data = await request(`/api/v1/chat/conversations/${this.data.id}/messages`, { data: params })
      const list = Array.isArray(data) ? data : (data && data.items) || []
      if (!list.length) return
      const added = list.map((m) => ({
        id: m.id, content: m.content, mine: !!m.mine, timeText: this.formatTime(m.created_at),
      }))
      this.setData({
        messages: this.data.messages.concat(added),
        lastId: added[added.length - 1].id,
      })
      this.markRead()
      this.scrollBottom()
    } catch (_) {}
  },

  async markRead() {
    try {
      await request(`/api/v1/chat/conversations/${this.data.id}/read`, { method: 'POST' })
    } catch (_) {}
  },

  formatTime(dt) {
    if (!dt) return ''
    const d = new Date(dt)
    return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  },

  onDraftInput(e) { this.setData({ draft: e.detail.value }) },

  async onSend() {
    const content = (this.data.draft || '').trim()
    if (!content) return
    try {
      const m = await request(`/api/v1/chat/conversations/${this.data.id}/messages/send`, {
        method: 'POST',
        data: { content },
      })
      this.setData({
        messages: this.data.messages.concat([{
          id: m.id, content: m.content, mine: true, timeText: this.formatTime(m.created_at),
        }]),
        draft: '',
        lastId: m.id,
      })
      this.scrollBottom()
    } catch (e) {
      wx.showToast({ title: e.message || '发送失败', icon: 'none' })
    }
  },

  scrollBottom() {
    this.setData({ scrollToMessage: 'msg-' + this.data.messages.length })
  },
})
