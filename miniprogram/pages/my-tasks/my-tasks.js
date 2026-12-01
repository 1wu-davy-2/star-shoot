const { request } = require('../../utils/api')
const { isLoggedIn } = require('../../utils/auth')
const { ORDER_STATUS_LABELS } = require('../../utils/constants')

const TABS = [
  { key: '', label: '全部' },
  { key: 'applied', label: '待接单' },
  { key: 'shipped', label: '待拍摄' },
  { key: 'submitted', label: '待审核' },
  { key: 'returning', label: '待寄回' },
  { key: 'completed', label: '已完成' },
]

// 状态分组（一个 tab 对应多个状态）
const TAB_STATUSES = {
  applied: ['applied', 'selected'],
  shipped: ['shipped', 'shooting'],
  submitted: ['submitted'],
  returning: ['returning'],
  completed: ['completed'],
}

Page({
  data: {
    tabs: TABS,
    activeTab: '',
    viewState: 'loading',
    orders: [],
    visibleOrders: [],
  },

  onLoad() {
    if (!isLoggedIn()) {
      wx.showToast({ title: '请先登录', icon: 'none' })
      setTimeout(() => wx.navigateTo({ url: '/pages/login/login' }), 600)
      return
    }
    this.loadOrders()
  },

  onShow() {
    if (isLoggedIn() && this.data.viewState !== 'loading') this.loadOrders()
  },

  onPullDownRefresh() {
    this.loadOrders().then(() => wx.stopPullDownRefresh())
  },

  async loadOrders() {
    this.setData({ viewState: 'loading' })
    try {
      const data = await request('/api/v1/tasks/orders')
      const list = Array.isArray(data) ? data : (data && data.items) || []
      const orders = list.map((o) => ({
        id: o.id,
        title: (o.task && o.task.title) || '任务',
        commission: (o.task && o.task.commission) || 0,
        status: o.status,
        statusLabel: ORDER_STATUS_LABELS[o.status] || o.status,
        shipNo: o.ship_no || '',
        cover: (o.task && o.task.cover_url) || '',
      }))
      this.setData({
        orders,
        visibleOrders: this.filterOrders(orders, this.data.activeTab),
        viewState: orders.length ? 'ready' : 'empty',
      })
    } catch (e) {
      this.setData({ viewState: 'error' })
    }
  },

  filterOrders(list, tab) {
    if (!tab) return list
    const statuses = TAB_STATUSES[tab] || []
    return list.filter((o) => statuses.indexOf(o.status) >= 0)
  },

  onTabTap(e) {
    const activeTab = e.currentTarget.dataset.key
    this.setData({
      activeTab,
      visibleOrders: this.filterOrders(this.data.orders, activeTab),
    })
  },

  onOrderTap(e) {
    wx.navigateTo({ url: `/pages/order-detail/order-detail?id=${e.currentTarget.dataset.id}` })
  },

  handleRetry() { this.loadOrders() },
})
