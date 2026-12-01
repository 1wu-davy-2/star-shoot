const { request } = require('../../utils/api')
const { CATEGORIES } = require('../../utils/constants')

Page({
  data: {
    viewState: 'loading', // loading | empty | error | ready
    categories: CATEGORIES,
    catsExpanded: false,
    category: '',
    keyword: '',
    tasks: [],
    notice: null,
    visibleCategories: [],
  },

  onLoad() {
    this.updateVisibleCategories()
    this.loadNotice()
    this.loadTasks()
  },

  onPullDownRefresh() {
    this.loadTasks().then(() => wx.stopPullDownRefresh())
  },

  updateVisibleCategories() {
    const cats = this.data.categories
    this.setData({ visibleCategories: this.data.catsExpanded ? cats : cats.slice(0, 7) })
  },

  async loadNotice() {
    try {
      const data = await request('/api/v1/ops/notices?page_size=1', { auth: false })
      const items = Array.isArray(data) ? data : (data && data.items) || []
      if (items.length) this.setData({ notice: items[0] })
    } catch (_) {}
  },

  async loadTasks() {
    this.setData({ viewState: 'loading' })
    try {
      const params = {}
      if (this.data.category) params.category = this.data.category
      if (this.data.keyword) params.keyword = this.data.keyword
      const data = await request('/api/v1/tasks/tasks', { auth: false, data: params })
      const list = Array.isArray(data) ? data : (data && data.items) || []
      // 预计算展示字段（WXML 不支持函数调用）
      const tasks = list.map((t) => ({
        id: t.id,
        title: t.title,
        categoryLabel: this.categoryLabel(t.category),
        typeLabel: t.type === 'gift' ? '赠拍' : '寄拍',
        commission: t.commission,
        cover: t.cover_url || (t.image_urls && t.image_urls[0]) || '',
        applicants: t.applicant_count || 0,
        deadlineText: this.formatDeadline(t.deadline),
      }))
      this.setData({ tasks, viewState: tasks.length ? 'ready' : 'empty' })
    } catch (e) {
      this.setData({ viewState: 'error' })
    }
  },

  categoryLabel(value) {
    const cat = CATEGORIES.find((c) => c.value === value)
    return cat ? cat.label : (value || '其他')
  },

  formatDeadline(dt) {
    if (!dt) return ''
    const d = new Date(dt)
    if (isNaN(d.getTime())) return ''
    const diff = d.getTime() - Date.now()
    if (diff <= 0) return '已截止'
    const days = Math.ceil(diff / 86400000)
    if (days <= 1) return '今日截止'
    return `${days}天后截止`
  },

  toggleCats() {
    this.setData({ catsExpanded: !this.data.catsExpanded }, () => this.updateVisibleCategories())
  },

  onCategoryTap(e) {
    this.setData({ category: e.currentTarget.dataset.value }, () => this.loadTasks())
  },

  onKeywordInput(e) {
    this.setData({ keyword: e.detail.value })
  },

  onSearch() {
    this.loadTasks()
  },

  onTaskTap(e) {
    wx.navigateTo({ url: `/pages/task-detail/task-detail?id=${e.currentTarget.dataset.id}` })
  },

  onNoticeTap() {
    wx.navigateTo({ url: '/pages/notices/notices' })
  },

  handleRetry() {
    this.loadTasks()
  },
})
