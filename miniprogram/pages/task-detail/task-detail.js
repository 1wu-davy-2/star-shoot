const { request } = require('../../utils/api')
const { isLoggedIn } = require('../../utils/auth')
const { CATEGORY_LABELS, TASK_TYPE_LABELS } = require('../../utils/constants')

Page({
  data: {
    id: '',
    viewState: 'loading',
    task: null,
    categoryLabel: '',
    typeLabel: '',
    minPhotos: 3,
    requireVideo: false,
  },

  onLoad(options) {
    this.setData({ id: options.id || '' })
    this.loadDetail()
  },

  async loadDetail() {
    try {
      const t = await request(`/api/v1/tasks/tasks/${this.data.id}`, { auth: false })
      this.setData({
        viewState: 'ready',
        task: t,
        categoryLabel: CATEGORY_LABELS[t.category] || t.category || '其他',
        typeLabel: TASK_TYPE_LABELS[t.type] || '寄拍',
        minPhotos: t.min_photos || 3,
        requireVideo: !!t.require_video,
      })
    } catch (e) {
      this.setData({ viewState: 'error' })
    }
  },

  async onApply() {
    if (!isLoggedIn()) {
      wx.showToast({ title: '请先登录', icon: 'none' })
      setTimeout(() => wx.navigateTo({ url: '/pages/login/login' }), 600)
      return
    }
    try {
      const ready = await request('/api/v1/accounts/me/readiness')
      if (!ready.ready) {
        const missing = (ready.missing || []).join('、')
        wx.showModal({
          title: '请先完善资料',
          content: `还缺少：${missing || '必要资料'}，完善后即可报名`,
          confirmText: '知道了',
          showCancel: false,
        })
        return
      }
      await request(`/api/v1/tasks/tasks/${this.data.id}/apply`, {
        method: 'POST',
        data: { note: '小程序报名' },
      })
      wx.showToast({ title: '报名成功', icon: 'success' })
    } catch (e) {
      wx.showToast({ title: e.message || '报名失败', icon: 'none' })
    }
  },

  onPreviewImage(e) {
    const url = e.currentTarget.dataset.url
    if (!url) return
    wx.previewImage({ urls: [url], current: url })
  },

  onCopyLink(e) {
    const url = e.currentTarget.dataset.url
    wx.setClipboardData({
      data: url,
      success: () => wx.showToast({ title: '链接已复制', icon: 'none' }),
    })
  },

  handleRetry() { this.loadDetail() },
})
