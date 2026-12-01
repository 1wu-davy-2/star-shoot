const { request } = require('../../utils/api')
const { isLoggedIn, currentUser, logout } = require('../../utils/auth')

Page({
  data: {
    loggedIn: false,
    nickname: '星拍达人',
    avatarInitial: '星',
    phone: '',
    verified: false,
    completion: 0,
    missingLabels: [],
    menuGroups: [
      {
        key: 'task',
        items: [
          { key: 'my-tasks', text: '我的任务', path: '/pages/my-tasks/my-tasks' },
          { key: 'messages', text: '我的消息', path: '/pages/messages/messages' },
        ],
      },
      {
        key: 'account',
        items: [
          { key: 'readiness', text: '完善资料', path: '' },
          { key: 'alipay', text: '支付宝实名', path: '' },
        ],
      },
      {
        key: 'other',
        items: [
          { key: 'notices', text: '平台公告', path: '/pages/notices/notices' },
          { key: 'help', text: '帮助中心', path: '' },
        ],
      },
    ],
  },

  onShow() {
    this.checkLogin()
  },

  checkLogin() {
    if (!isLoggedIn()) {
      this.setData({ loggedIn: false, nickname: '星拍达人', avatarInitial: '星', completion: 0 })
      return
    }
    const user = currentUser() || {}
    this.setData({
      loggedIn: true,
      nickname: user.nickname || user.phone || '星拍达人',
      avatarInitial: (user.nickname || user.phone || '星').slice(0, 1),
      phone: user.phone || '',
      verified: !!user.alipay_verified,
    })
    this.loadReadiness()
  },

  async loadReadiness() {
    try {
      const d = await request('/api/v1/accounts/me/readiness')
      const labels = { profile: '基本资料', photos: '日常照片', address: '收货地址' }
      const missing = d.missing || []
      const total = 3
      this.setData({
        completion: Math.round((total - missing.length) / total * 100),
        missingLabels: missing.map((x) => labels[x] || x),
      })
    } catch (_) {}
  },

  onLoginTap() {
    wx.navigateTo({ url: '/pages/login/login' })
  },

  onMenuTap(e) {
    const path = e.currentTarget.dataset.path
    if (!path) {
      wx.showToast({ title: '该功能暂未接入', icon: 'none' })
      return
    }
    // tabBar 页面用 switchTab，其它用 navigateTo
    const tabPages = ['/pages/my-tasks/my-tasks', '/pages/messages/messages', '/pages/notices/notices']
    if (tabPages.indexOf(path) >= 0) {
      wx.switchTab({ url: path, fail: () => wx.navigateTo({ url: path }) })
    } else {
      wx.navigateTo({ url: path, fail: () => wx.showToast({ title: '页面暂未开放', icon: 'none' }) })
    }
  },

  onLogout() {
    wx.showModal({
      title: '退出登录',
      content: '确定退出当前账号吗？',
      success: (res) => {
        if (res.confirm) {
          logout()
          this.setData({ loggedIn: false, completion: 0 })
          wx.showToast({ title: '已退出', icon: 'none' })
        }
      },
    })
  },
})
