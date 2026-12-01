const { request } = require('../../utils/api')

const CHANNELS = [
  { key: '', label: '推荐' },
  { key: 'fashion', label: '服饰圈' },
  { key: 'beauty', label: '美妆圈' },
  { key: 'experience', label: '经验圈' },
]

Page({
  data: {
    channels: CHANNELS,
    activeChannel: '',
    viewState: 'loading',
    posts: [],
  },

  onLoad() { this.loadPosts() },
  onPullDownRefresh() { this.loadPosts().then(() => wx.stopPullDownRefresh()) },

  async loadPosts() {
    this.setData({ viewState: 'loading' })
    try {
      const params = this.data.activeChannel ? { category: this.data.activeChannel } : {}
      const data = await request('/api/v1/community/posts', { auth: false, data: params })
      const list = Array.isArray(data) ? data : (data && data.items) || []
      const posts = list.map((p) => ({
        id: p.id,
        title: p.title || '',
        content: p.content || '',
        author: (p.user && p.user.username) || p.author_name || '星拍达人',
        likeCount: p.like_count || 0,
        commentCount: p.comment_count || 0,
        timeText: this.formatTime(p.created_at),
      }))
      this.setData({ posts, viewState: posts.length ? 'ready' : 'empty' })
    } catch (e) {
      this.setData({ viewState: 'error' })
    }
  },

  formatTime(dt) {
    if (!dt) return ''
    const d = new Date(dt)
    return `${d.getMonth() + 1}-${d.getDate()}`
  },

  onChannelTap(e) {
    this.setData({ activeChannel: e.currentTarget.dataset.key }, () => this.loadPosts())
  },

  handleRetry() { this.loadPosts() },
})
