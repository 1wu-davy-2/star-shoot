const { request, uploadFile, getBaseUrl } = require('../../utils/api')
const { ORDER_STATUS_LABELS } = require('../../utils/constants')

const STEP_ORDER = {
  applied: 1, selected: 2, shipped: 2, shooting: 3,
  submitted: 4, returning: 4, completed: 5,
}

Page({
  data: {
    id: '',
    viewState: 'loading',
    order: null,
    statusLabel: '',
    step: 1,
    minPhotos: 3,
    requireVideo: false,
    photoCount: 0,
    videoCount: 0,
    assets: [],
    canStart: false,
    canUpload: false,
    canSubmit: false,
    returnNo: '',
  },

  onLoad(options) {
    this.setData({ id: options.id || '' })
    this.loadDetail()
  },

  onShow() {
    if (this.data.viewState !== 'loading') this.loadDetail()
  },

  async loadDetail() {
    try {
      const o = await request(`/api/v1/tasks/orders/${this.data.id}`)
      const task = o.task || {}
      const assets = (o.submitted_images || []).map((x) => ({
        id: x.id,
        url: this.absUrl(x.url),
        type: x.type || 'image',
      }))
      const photoCount = assets.filter((a) => a.type !== 'video').length
      const videoCount = assets.filter((a) => a.type === 'video').length
      const minPhotos = task.min_photos || 3
      const requireVideo = !!task.require_video
      this.setData({
        viewState: 'ready',
        order: o,
        statusLabel: ORDER_STATUS_LABELS[o.status] || o.status,
        step: STEP_ORDER[o.status] || 1,
        minPhotos,
        requireVideo,
        assets,
        photoCount,
        videoCount,
        canStart: o.status === 'shipped' || o.status === 'selected',
        canUpload: o.status === 'shooting' || assets.length > 0,
        canSubmit: o.status === 'shooting' && photoCount >= minPhotos && (!requireVideo || videoCount > 0),
        returnNo: o.return_no || '',
        referenceImages: (task.reference_images || []).map((x) => ({ url: this.absUrl(x.url || x) })),
        referenceLinks: task.reference_links || [],
        requirement: task.requirement || '请按商家要求完成拍摄',
      })
    } catch (e) {
      this.setData({ viewState: 'error' })
    }
  },

  // 相对路径转绝对 URL（image/video 组件需要完整地址）
  absUrl(url) {
    if (!url) return ''
    if (url.indexOf('http') === 0 || url.indexOf('data:') === 0) return url
    return getBaseUrl() + url
  },

  async onStartShooting() {
    try {
      await request(`/api/v1/tasks/orders/${this.data.id}/start-shooting`, { method: 'POST' })
      wx.showToast({ title: '已进入拍摄阶段', icon: 'success' })
      this.loadDetail()
    } catch (e) {
      wx.showToast({ title: e.message || '操作失败', icon: 'none' })
    }
  },

  onChooseMedia() {
    const remain = Math.max(1, 20 - this.data.assets.length)
    wx.chooseMedia({
      count: remain,
      mediaType: ['image', 'video'],
      sourceType: ['album', 'camera'],
      success: (res) => this.uploadFiles(res.tempFiles || []),
    })
  },

  async uploadFiles(files) {
    wx.showLoading({ title: '上传中…' })
    let ok = 0
    for (const f of files) {
      try {
        const isVideo = f.fileType === 'video'
        const asset = await uploadFile(f.tempFilePath, 'submission')
        const type = asset.type || (isVideo ? 'video' : 'image')
        this.setData({
          assets: this.data.assets.concat([{ id: asset.id, url: this.absUrl(asset.url), type }]),
        })
        ok += 1
      } catch (e) {
        wx.showToast({ title: '部分文件上传失败', icon: 'none' })
      }
    }
    wx.hideLoading()
    if (ok) {
      // 重新计算计数与提交条件
      const photoCount = this.data.assets.filter((a) => a.type !== 'video').length
      const videoCount = this.data.assets.filter((a) => a.type === 'video').length
      this.setData({
        photoCount,
        videoCount,
        canSubmit: this.data.order.status === 'shooting' && photoCount >= this.data.minPhotos
          && (!this.data.requireVideo || videoCount > 0),
      })
      wx.showToast({ title: `已上传 ${ok} 个`, icon: 'none' })
    }
  },

  onRemoveAsset(e) {
    const index = e.currentTarget.dataset.index
    const assets = this.data.assets.slice()
    assets.splice(index, 1)
    const photoCount = assets.filter((a) => a.type !== 'video').length
    const videoCount = assets.filter((a) => a.type === 'video').length
    this.setData({
      assets,
      photoCount,
      videoCount,
      canSubmit: this.data.order.status === 'shooting' && photoCount >= this.data.minPhotos
        && (!this.data.requireVideo || videoCount > 0),
    })
  },

  async onSubmit() {
    if (!this.data.canSubmit) {
      wx.showToast({ title: '请先满足返图数量与视频要求', icon: 'none' })
      return
    }
    try {
      const images = this.data.assets.map((a) => ({
        id: a.id,
        url: a.url.replace(getBaseUrl(), ''),
        type: a.type,
      }))
      await request(`/api/v1/tasks/orders/${this.data.id}/submit`, {
        method: 'POST',
        data: { images, note: '小程序提交成片' },
      })
      wx.showToast({ title: '提交成功', icon: 'success' })
      this.loadDetail()
    } catch (e) {
      wx.showToast({ title: e.message || '提交失败', icon: 'none' })
    }
  },

  onReturnNoInput(e) {
    this.setData({ returnNo: e.detail.value })
  },

  async onReturn() {
    if (!this.data.returnNo.trim()) {
      wx.showToast({ title: '请填写寄回单号', icon: 'none' })
      return
    }
    try {
      await request(`/api/v1/tasks/orders/${this.data.id}/mark-returned`, {
        method: 'POST',
        data: { return_no: this.data.returnNo.trim() },
      })
      wx.showToast({ title: '已记录寄回单号', icon: 'success' })
      this.loadDetail()
    } catch (e) {
      wx.showToast({ title: e.message || '提交失败', icon: 'none' })
    }
  },

  onPreview(e) {
    const url = e.currentTarget.dataset.url
    wx.previewImage({ urls: [url], current: url })
  },

  onCopyLink(e) {
    wx.setClipboardData({
      data: e.currentTarget.dataset.url,
      success: () => wx.showToast({ title: '链接已复制', icon: 'none' }),
    })
  },

  handleRetry() { this.loadDetail() },
})
