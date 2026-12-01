import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { authApi } from '@/api/modules/auth'
import { getAccessToken, setAccessToken, setRefreshToken, clearTokens } from '@/api/client'
import { useUserStore } from './user'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(getAccessToken())
  const refreshToken = ref(null)
  const loading = ref(false)

  const isAuthenticated = computed(() => !!token.value)

  function applySession(data = {}) {
    const access = data.access || data.access_token || data.token
    const refresh = data.refresh || data.refresh_token
    if (access) {
      token.value = access
      setAccessToken(access)
    }
    if (refresh) {
      refreshToken.value = refresh
      setRefreshToken(refresh)
    }
  }

  async function login(payload) {
    loading.value = true
    try {
      const data = await authApi.login(payload)
      applySession(data)
      await fetchProfile()
      return data
    } finally {
      loading.value = false
    }
  }

  async function register(payload) {
    loading.value = true
    try {
      const data = await authApi.register(payload)
      // 注册接口如直接返回 token 则同步落地，否则下一步走实名认证
      if (data && (data.access || data.token || data.access_token)) applySession(data)
      return data
    } finally {
      loading.value = false
    }
  }

  async function refresh() {
    const data = await authApi.refresh()
    applySession(data)
    return data
  }

  async function fetchProfile() {
    const userStore = useUserStore()
    try {
      return await userStore.fetchProfile()
    } catch (e) {
      // 资料拉取失败不阻断导航（例如后端尚未就绪）
      return null
    }
  }

  function logout() {
    authApi.logout()
    token.value = null
    refreshToken.value = null
    const userStore = useUserStore()
    userStore.reset()
  }

  // 联调/演示用：注入一个本地 token，便于直接访问需要登录的页面
  function useDemoSession() {
    applySession({ access: 'demo-access-token', refresh: 'demo-refresh-token' })
  }

  return {
    token, refreshToken, loading, isAuthenticated,
    login, register, refresh, fetchProfile, logout, useDemoSession,
  }
})
