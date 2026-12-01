const { request } = require('../../utils/api')
const { NOTICE_LEVEL_LABELS } = require('../../utils/constants')

Page({
  data: { viewState: 'loading', notices: [] },

  onLoad() { this.loadList() },
  onPullDownRefresh() { this.loadList().then(() => wx.stopPullDownRefresh()) },

  async loadList() {
    try {
      const data = await request('/api/v1/ops/notices?page_size=100', { auth: false })
      const list = Array.isArray(data) ? data : (data && data.items) || []
      const notices = list.map((n) => ({
        id: n.id,
        title: n.title,
        content: n.content,
        levelLabel: NOTICE_LEVEL_LABELS[n.level] || '普通',
        pinned: !!n.is_pinned,
        timeText: this.formatTime(n.published_at),
        expanded: false,
      }))
      this.setData({ notices, viewState: notices.length ? 'ready' : 'empty' })
    } catch (e) {
      this.setData({ viewState: 'error' })
    }
  },

  formatTime(dt) {
    if (!dt) return ''
    const d = new Date(dt)
    return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`
  },

  onToggleExpand(e) {
    const index = e.currentTarget.dataset.index
    const key = `notices[${index}].expanded`
    this.setData({ [key]: !this.data.notices[index].expanded })
  },

  handleRetry() { this.loadList() },
})
