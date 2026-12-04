import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { userApi, mediaUrl } from '@/api/modules/user'

/** 用户资料 / 等级状态 */
export const useUserStore = defineStore('user', () => {
  const profile = ref(null)
  const level = ref(null)
  const levels = ref([])
  const loading = ref(false)

  // 资料完善相关（身高/体重/三围/用户类型、照片、地址）
  const profileDetail = ref(null)
  const photos = ref([])
  const photoCount = ref(0)
  const photoLimits = ref({ min: 6, max: 20 })
  const address = ref(null)
  const readiness = ref(null)
  // 实名状态：'' 未知 / unbound / pending / verified / rejected
  const alipayStatus = ref('')
  const alipayInfo = ref(null)
  // 钱包余额（我的页展示用，与钱包页同源）
  const wallet = ref(null)

  const completedOrders = computed(() => profile.value?.completed_orders ?? 0)
  const levelName = computed(() => level.value?.name || profile.value?.level_name || '—')

  /** 头像地址：后端返回相对路径，统一拼成可直接用于 <img> 的地址 */
  const avatarUrl = computed(() => mediaUrl(profileDetail.value?.avatar || profile.value?.avatar || ''))

  /** 资料完成度 0-100：按 profile/photos/address 三块均分 */
  const completion = computed(() => {
    const missing = readiness.value?.missing
    if (Array.isArray(missing)) {
      return Math.round(((3 - Math.min(missing.length, 3)) / 3) * 100)
    }
    // readiness 接口不可用时按本地已有数据兜底估算
    if (!profileDetail.value) return 0
    let done = 0
    const d = profileDetail.value
    const bodyFilled = ['height_cm', 'weight_kg', 'bust_cm', 'waist_cm', 'hip_cm', 'user_type']
      .every((k) => d[k] !== null && d[k] !== undefined && d[k] !== '')
    if (d.completed || (bodyFilled && (d.age || d.age_hidden))) done += 1
    if (photoCount.value >= photoLimits.value.min) done += 1
    if (address.value) done += 1
    return Math.round((done / 3) * 100)
  })

  /** 未完成的资料项，用于「资料 80% · 待上传照片」提示 */
  const missingLabels = computed(() => {
    const map = { profile: '基本资料', photos: '日常照片', address: '收货地址' }
    const missing = readiness.value?.missing
    if (Array.isArray(missing)) {
      return missing.filter((k) => map[k]).map((k) => map[k])
    }
    if (!profileDetail.value && !photoCount.value && !address.value) return []
    const labels = []
    if (!profileDetail.value?.completed) labels.push(map.profile)
    if (photoCount.value < photoLimits.value.min) labels.push(map.photos)
    if (!address.value) labels.push(map.address)
    return labels
  })

  async function fetchProfile() {
    loading.value = true
    try {
      const data = await userApi.getMe()
      profile.value = data?.profile || data || null
      if (data?.level) level.value = data.level
      return profile.value
    } finally {
      loading.value = false
    }
  }

  async function fetchLevels() {
    const data = await userApi.getLevels()
    levels.value = Array.isArray(data) ? data : (data?.items || [])
    if (data?.current) level.value = data.current
    return levels.value
  }

  async function updateAlipay(payload) {
    const data = await userApi.updateAlipay(payload)
    alipayInfo.value = data || null
    // PUT 响应带 status：pending（审核中）/ verified，不能凭提交成功就认为已实名
    alipayStatus.value = data?.status || 'pending'
    if (profile.value && alipayStatus.value === 'verified') {
      profile.value = { ...profile.value, alipay_verified: true }
    }
    return data
  }

  /** 查询实名状态；接口未上线时静默降级为 /me 的 alipay_verified */
  async function fetchAlipay() {
    try {
      const data = await userApi.getAlipay()
      alipayInfo.value = data || null
      alipayStatus.value = data?.status || ''
      return alipayStatus.value
    } catch (e) {
      alipayStatus.value = ''
      return ''
    }
  }

  // ---------- 资料完善 ----------
  async function fetchProfileDetail() {
    const data = await userApi.getProfileDetail()
    profileDetail.value = data || null
    return profileDetail.value
  }

  async function saveProfileDetail(payload) {
    const data = await userApi.updateProfileDetail(payload)
    // 后端可能返回最新详情；没有则本地合并，保证页面即时可用
    profileDetail.value = data && typeof data === 'object'
      ? { ...(profileDetail.value || {}), ...data }
      : { ...(profileDetail.value || {}), ...payload }
    return profileDetail.value
  }

  /** 照片列表 + 阈值（后端下发 min_required/max_allowed，不写死） */
  async function fetchPhotos() {
    const data = await userApi.getPhotos()
    if (Array.isArray(data)) {
      photos.value = data
      photoCount.value = data.length
      return photos.value
    }
    photos.value = data?.items || []
    photoCount.value = Number.isFinite(data?.count) ? data.count : photos.value.length
    if (Number.isFinite(data?.min_required)) photoLimits.value.min = data.min_required
    if (Number.isFinite(data?.max_allowed)) photoLimits.value.max = data.max_allowed
    return photos.value
  }

  /** 上传照片；重复图返回 {duplicated:true}，由页面提示"这张已上传过" */
  async function uploadPhoto(file) {
    const data = await userApi.uploadPhoto(file)
    if (data?.duplicated) return { duplicated: true, item: data }
    if (data?.id) {
      photos.value = [...photos.value, data]
      photoCount.value += 1
    }
    return data
  }

  async function deletePhoto(id) {
    await userApi.deletePhoto(id)
    photos.value = photos.value.filter((p) => p.id !== id)
    photoCount.value = Math.max(photoCount.value - 1, 0)
  }

  async function uploadAvatar(file) {
    const data = await userApi.uploadAvatar(file)
    const url = data?.url || ''
    if (url) {
      profileDetail.value = { ...(profileDetail.value || {}), avatar: url }
      if (profile.value) profile.value = { ...profile.value, avatar: url }
    }
    return url
  }

  async function fetchAddress() {
    const data = await userApi.getAddress()
    // 无记录时后端返回全空对象 + is_default:true，按空表单处理
    const empty = !data || !(data.receiver_name || data.phone || data.detail)
    address.value = empty ? null : data
    return data
  }

  async function saveAddress(payload) {
    const data = await userApi.updateAddress(payload)
    address.value = data && typeof data === 'object'
      ? { ...(address.value || {}), ...data }
      : { ...(address.value || {}), ...payload }
    return address.value
  }

  async function fetchReadiness() {
    const data = await userApi.getReadiness()
    readiness.value = data || null
    return readiness.value
  }

  /** 钱包余额：与 /m/wallet 同源，避免两处金额不一致 */
  async function fetchWallet() {
    try {
      const { walletApi } = await import('@/api/modules/wallet')
      const data = await walletApi.getWallet()
      wallet.value = data || null
      return wallet.value
    } catch (e) {
      return wallet.value
    }
  }

  function reset() {
    profile.value = null
    level.value = null
    levels.value = []
    profileDetail.value = null
    photos.value = []
    photoCount.value = 0
    photoLimits.value = { min: 6, max: 20 }
    address.value = null
    readiness.value = null
    alipayStatus.value = ''
    alipayInfo.value = null
    wallet.value = null
  }

  return {
    profile, level, levels, loading, completedOrders, levelName,
    profileDetail, photos, photoCount, photoLimits, address, readiness,
    alipayStatus, alipayInfo, wallet,
    avatarUrl, completion, missingLabels,
    fetchProfile, fetchLevels, updateAlipay, fetchAlipay, fetchWallet,
    fetchProfileDetail, saveProfileDetail, fetchPhotos, uploadPhoto, deletePhoto,
    uploadAvatar, fetchAddress, saveAddress, fetchReadiness,
    reset,
  }
})
