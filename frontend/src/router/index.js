import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { defaultHome } from '@/utils/portal'

/**
 * 三端路由分组
 *  /m         接单端（移动端 H5，390px 基准）
 *  /merchant  商家端（Web 后台）
 *  /admin     管理端（Web 后台）
 * meta.requiresAuth 为 true 的页面必须通过路由守卫登录校验。
 */
/**
 * 本地多端口联调：不同端口默认进入不同端（见 utils/portal.js）。
 */
const routes = [
  { path: '/', redirect: () => defaultHome() },

  {
    path: '/m',
    children: [
      // 公开页
      { path: 'login', name: 'login', component: () => import('@/views/mobile/LoginView.vue'), meta: { title: '登录' } },
      { path: 'register', name: 'register', component: () => import('@/views/mobile/RegisterView.vue'), meta: { title: '注册' } },
      { path: 'verify', name: 'verify', component: () => import('@/views/mobile/VerifyView.vue'), meta: { title: '实名认证' } },

      // 需登录
      { path: 'home', name: 'home', component: () => import('@/views/mobile/HomeView.vue'), meta: { title: '任务大厅', requiresAuth: true } },
      { path: 'task/:id', name: 'task-detail', component: () => import('@/views/mobile/TaskDetailView.vue'), meta: { title: '任务详情', requiresAuth: true } },
      { path: 'order/:id', name: 'order-detail', component: () => import('@/views/mobile/OrderDetailView.vue'), meta: { title: '任务详情', requiresAuth: true } },
      { path: 'tasks', name: 'my-tasks', component: () => import('@/views/mobile/MyTasksView.vue'), meta: { title: '我的任务', requiresAuth: true } },
      { path: 'level', name: 'level', component: () => import('@/views/mobile/LevelView.vue'), meta: { title: '接单等级', requiresAuth: true } },
      { path: 'community/:id', name: 'community-detail', component: () => import('@/views/mobile/CommunityDetailView.vue'), meta: { title: '帖子详情', requiresAuth: true } },
      { path: 'user/:id', name: 'user-profile', component: () => import('@/views/mobile/UserProfileView.vue'), meta: { title: '用户主页', requiresAuth: true } },
      { path: 'messages', name: 'messages', component: () => import('@/views/mobile/MessagesView.vue'), meta: { title: '消息', requiresAuth: true } },
      { path: 'chat/:id', name: 'chat-detail', component: () => import('@/views/mobile/ChatDetailView.vue'), meta: { title: '聊天', requiresAuth: true } },
      { path: 'settings', name: 'settings', component: () => import('@/views/mobile/SettingsView.vue'), meta: { title: '设置', requiresAuth: true } },
      { path: 'help', name: 'help', component: () => import('@/views/mobile/HelpView.vue'), meta: { title: '帮助中心', requiresAuth: true } },
      { path: 'about', name: 'about', component: () => import('@/views/mobile/AboutView.vue'), meta: { title: '关于星拍', requiresAuth: true } },
      { path: 'legal', name: 'legal', component: () => import('@/views/mobile/LegalView.vue'), meta: { title: '用户协议与隐私政策', requiresAuth: true } },
      { path: 'notices', name: 'notices', component: () => import('@/views/mobile/NoticeListView.vue'), meta: { title: '公告', requiresAuth: true } },
      { path: 'community', name: 'community', component: () => import('@/views/mobile/CommunityView.vue'), meta: { title: '接单社区', requiresAuth: true } },
      { path: 'wallet', name: 'wallet', component: () => import('@/views/mobile/WalletView.vue'), meta: { title: '我的钱包', requiresAuth: true } },
      { path: 'me', name: 'me', component: () => import('@/views/mobile/MeView.vue'), meta: { title: '个人中心', requiresAuth: true } },

      // 注册后强制资料完善（两步）
      { path: 'onboarding/basic', name: 'onboarding-basic', component: () => import('@/views/mobile/OnboardingBasicView.vue'), meta: { title: '完善基本资料', requiresAuth: true } },
      { path: 'onboarding/address', name: 'onboarding-address', component: () => import('@/views/mobile/OnboardingAddressView.vue'), meta: { title: '填写收货地址', requiresAuth: true } },
    ],
  },

  {
    path: '/merchant',
    children: [
      { path: 'dashboard', name: 'merchant-dashboard', component: () => import('@/views/merchant/DashboardView.vue'), meta: { title: '数据概览', requiresAuth: true } },
    ],
  },

  {
    path: '/admin',
    children: [
      { path: 'overview', name: 'admin-overview', component: () => import('@/views/admin/OverviewView.vue'), meta: { title: '平台总览', requiresAuth: true } },
    ],
  },

  { path: '/:pathMatch(.*)*', redirect: () => defaultHome() },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    return { top: 0 }
  },
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  // 刷新页面后 token 由 client.js 从 localStorage 恢复；后续接入 httpOnly cookie 后
  // 这里应改为 await auth.fetchProfile() 校验会话有效性。
  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.title) document.title = `${to.meta.title} · 星拍 StarPick`
})

export default router
