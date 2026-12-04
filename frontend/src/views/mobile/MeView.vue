<script setup>
import TabBar from '@/components/TabBar.vue'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const auth = useAuthStore()
const user = useUserStore()

const avatarInput = ref(null)
const avatarUploading = ref(false)

const avatarUrl = computed(() => user.avatarUrl)
const displayName = computed(() => user.profile?.nickname || user.profileDetail?.nickname || '星拍达人')
const initial = computed(() => (displayName.value || '星').slice(0, 1))
const phoneText = computed(() => {
  const phone = user.profile?.phone || ''
  if (/^\d{11}$/.test(phone)) return `手机号 ${phone.slice(0, 3)}****${phone.slice(7)}`
  return '手机号未绑定'
})
const verified = computed(() => !!user.profile?.alipay_verified)
const alipayState = computed(() => (verified.value ? 'verified' : (user.alipayStatus || 'unbound')))
const verifyText = computed(() => ({
  verified: '已实名',
  pending: '审核中',
  rejected: '未通过',
}[alipayState.value] || '未实名'))
const completion = computed(() => user.completion)
const missingText = computed(() => user.missingLabels.join('、'))
const photoCount = computed(() => user.photoCount)

/** 钱包余额：与钱包页同源，未加载时显示 -- */
const balanceText = computed(() => {
  const b = user.wallet?.balance
  if (b === undefined || b === null) return '--'
  const n = Number(b)
  if (!Number.isFinite(n)) return '--'
  return n.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
})

/** 接单数 / 等级 / 完成率：全部取后端真实数据 */
const orderCount = computed(() => user.completedOrders ?? 0)
const levelNo = computed(() => user.profile?.level ?? 1)
const levelLabel = computed(() => user.levelName || '新人')

/** 下一级还差几单（阈值与后端 accounts.constants.LEVELS 对齐） */
const LEVEL_MIN = { 1: 0, 2: 5, 3: 15, 4: 30, 5: 50, 6: 80, 7: 120, 8: 180, 9: 260 }
const nextLevelTip = computed(() => {
  const cur = levelNo.value
  if (cur >= 9) return '已是最高等级'
  const need = (LEVEL_MIN[cur + 1] ?? 0) - orderCount.value
  if (need <= 0) return '可升级'
  return `差 ${need} 单升级`
})

/**
 * 等级勋章的视觉分档（与后端 LEVELS 的 9 级对应）：
 * 1-2 新人灰 / 3-4 熟练蓝 / 5-6 金牌金 / 7-8 钻石紫 / 9 殿堂渐变
 */
const medalTier = computed(() => {
  const lv = Number(levelNo.value) || 1
  if (lv >= 9) return 'crown'
  if (lv >= 7) return 'diamond'
  if (lv >= 5) return 'gold'
  if (lv >= 3) return 'silver'
  return 'bronze'
})

/** 自动发帖开关：本地持久化（后端暂无用户级开关字段） */
const AUTO_POST_KEY = 'starpick.autoPost'
const autoPost = ref(readAutoPost())

function readAutoPost() {
  try {
    const v = localStorage.getItem(AUTO_POST_KEY)
    return v === null ? true : v === '1'
  } catch (e) {
    return true
  }
}

function toggleAutoPost() {
  autoPost.value = !autoPost.value
  try {
    localStorage.setItem(AUTO_POST_KEY, autoPost.value ? '1' : '0')
  } catch (e) { /* 隐私模式忽略 */ }
  toast(autoPost.value ? '已开启：订单完成后自动同步到社区' : '已关闭：订单完成后不再自动发帖')
}

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

async function loadData() {
  await Promise.allSettled([
    user.fetchProfile(),
    user.fetchProfileDetail(),
    user.fetchPhotos(),
    user.fetchAddress(),
    user.fetchReadiness(),
    user.fetchAlipay(),
    user.fetchWallet(),
  ])
}

onMounted(loadData)

function pickAvatar() {
  avatarInput.value?.click()
}

async function onAvatarChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  if (!file.type.startsWith('image/')) {
    toast('仅支持上传图片文件')
    return
  }
  if (file.size > 8 * 1024 * 1024) {
    toast('头像图片不能超过 8MB')
    return
  }
  avatarUploading.value = true
  try {
    await user.uploadAvatar(file)
    toast('头像已更新（已居中裁切）')
  } catch (e) {
    toast(e?.message || '头像上传失败，请稍后重试')
  } finally {
    avatarUploading.value = false
  }
}

function goVerify() {
  if (verified.value) {
    toast('已完成支付宝实名认证')
    return
  }
  if (alipayState.value === 'pending') {
    toast('实名信息审核中，请耐心等待')
    return
  }
  router.push('/m/verify')
}

function goOnboarding(focus) {
  // 从「我的」进入引导页时带上 from=me，页面内的返回会回到这里
  const query = { from: 'me' }
  if (focus) query.focus = focus
  if (focus === 'address') {
    router.push({ name: 'onboarding-address', query })
    return
  }
  router.push({ name: 'onboarding-basic', query })
}

function logout() {
  auth.logout()
  router.push('/m/login')
}
</script>

<template>
  <div class="page">
    <div class="me-hero">
      <button class="me-av" type="button" :class="{ busy: avatarUploading }" title="点击更换头像，图片将居中裁切为正方形" @click="pickAvatar">
        <img v-if="avatarUrl" :src="avatarUrl" alt="我的头像" />
        <span v-else>{{ initial }}</span>
        <span class="cam"><svg class="icon"><use href="#i-camera" /></svg></span>
      </button>
      <input ref="avatarInput" class="file" type="file" accept="image/*" @change="onAvatarChange" />
      <div class="me-info">
        <b>{{ displayName }}</b>
        <span>{{ phoneText }} · {{ verifyText }}</span>
      </div>
      <!-- 等级勋章：点击进等级中心 -->
      <button class="level-medal" :class="`tier-${medalTier}`" type="button" @click="router.push('/m/level')">
        <span class="lm-crown">
          <svg class="icon"><use href="#i-star" /></svg>
        </span>
        <span class="lm-text">
          <b>Lv{{ levelNo }}</b>
          <em>{{ levelLabel }}</em>
        </span>
      </button>
      <button class="nav-act" type="button" @click="router.push('/m/settings')"><svg class="icon"><use href="#i-setting" /></svg></button>
    </div>

    <div class="progress-card">
      <div class="pc-top">
        <b>资料完成度 {{ completion }}%</b>
        <span class="tag" :class="completion >= 100 ? 'g' : 'y'">{{ completion >= 100 ? '已完善' : '待完善' }}</span>
      </div>
      <div class="bar"><i :style="{ width: `${completion}%` }" /></div>
      <div class="pc-foot">
        <span class="muted mini">{{ completion >= 100 ? '资料齐全，接单成功率更高' : `还差：${missingText || '资料信息'}` }}</span>
        <button class="pc-act" type="button" @click="goOnboarding()">{{ completion >= 100 ? '查看资料' : '去完善' }}</button>
      </div>
    </div>

    <div class="me-stats">
      <div class="me-stat"><b>{{ orderCount }}</b><span>完成单数</span></div>
      <div class="me-stat"><b>{{ levelLabel }}</b><span>当前等级</span></div>
      <div class="me-stat" @click="router.push('/m/level')"><b class="brand">Lv{{ levelNo }} ⟩</b><span>等级</span></div>
      <div class="me-stat"><b>{{ photoCount }}</b><span>日常照</span></div>
    </div>

    <div class="menu">
      <div class="menu-item" @click="goOnboarding()"><svg class="icon"><use href="#i-edit" /></svg>完善资料<span class="right">资料 {{ completion }}% <svg class="icon"><use href="#i-right" /></svg></span></div>
      <div class="menu-item" @click="router.push('/m/level')"><svg class="icon"><use href="#i-star" /></svg>我的等级<span class="right">{{ levelLabel }} · {{ nextLevelTip }} <svg class="icon"><use href="#i-right" /></svg></span></div>
      <div class="menu-item" @click="goVerify"><svg class="icon"><use href="#i-shield" /></svg>支付宝实名<span class="right">{{ verifyText }} <svg class="icon"><use href="#i-right" /></svg></span></div>
      <div class="menu-item" @click="router.push('/m/wallet')"><svg class="icon"><use href="#i-wallet" /></svg>我的钱包<span class="right">¥{{ balanceText }} <svg class="icon"><use href="#i-right" /></svg></span></div>
      <div class="menu-item" @click="goOnboarding('photos')"><svg class="icon"><use href="#i-camera" /></svg>我的照片<span class="right">{{ photoCount }} 张 <svg class="icon"><use href="#i-right" /></svg></span></div>
      <div class="menu-item" @click="router.push({ path: '/m/onboarding/address', query: { from: 'me' } })"><svg class="icon"><use href="#i-box" /></svg>收货地址<span class="right">{{ user.address ? '已填写' : '未填写' }} <svg class="icon"><use href="#i-right" /></svg></span></div>
    </div>

    <div class="menu">
      <div class="menu-item" @click="toggleAutoPost"><svg class="icon"><use href="#i-edit" /></svg>社区自动发帖<span class="right">{{ autoPost ? '已开启' : '已关闭' }} <svg class="icon"><use href="#i-right" /></svg></span></div>
      <div class="menu-item" @click="router.push('/m/community')"><svg class="icon"><use href="#i-chat" /></svg>我的帖子<span class="right"><svg class="icon"><use href="#i-right" /></svg></span></div>
      <div class="menu-item" @click="router.push('/m/help')"><svg class="icon"><use href="#i-help" /></svg>帮助中心<span class="right"><svg class="icon"><use href="#i-right" /></svg></span></div>
      <div class="menu-item" @click="logout"><svg class="icon"><use href="#i-lock" /></svg>退出登录<span class="right"><svg class="icon"><use href="#i-right" /></svg></span></div>
    </div>

    <TabBar />
  </div>
</template>

<style scoped>
.me-hero { background: #fff; padding: 18px 14px; display: flex; align-items: center; gap: 12px; border-bottom: 1px solid var(--line); position: sticky; top: 0; z-index: 15; }
.me-av {
  width: 52px; height: 52px; border-radius: 50%; flex: none;
  background: #F3E4E8; color: #A85C74; border: none; padding: 0;
  display: flex; align-items: center; justify-content: center;
  font-size: 20px; font-weight: 700; position: relative; overflow: hidden;
}
.me-av img { width: 100%; height: 100%; object-fit: cover; }
.me-av.busy { opacity: .6; }
.me-av .cam {
  position: absolute; right: 2px; bottom: 2px; width: 17px; height: 17px;
  border-radius: 50%; background: #fff; display: flex; align-items: center; justify-content: center;
  box-shadow: var(--sh); color: var(--ink-2);
}
.me-av .cam .icon { width: 10px; height: 10px; }
.file { display: none; }
.me-info { flex: 1; min-width: 0; }
.me-info b { font-size: 16px; display: block; }
.me-info span { font-size: 10px; color: var(--ink-3); }

/* 等级勋章 */
.level-medal {
  display: flex; align-items: center; gap: 5px; flex: none;
  border: 1px solid transparent; border-radius: 20px;
  padding: 4px 9px 4px 5px; cursor: pointer; font-family: inherit;
  transition: transform .12s;
}
.level-medal:active { transform: scale(.95); }
.lm-crown { width: 19px; height: 19px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex: none; }
.lm-crown .icon { width: 11px; height: 11px; }
.lm-text { display: flex; flex-direction: column; align-items: flex-start; line-height: 1.15; }
.lm-text b { font-size: 11px; font-weight: 800; }
.lm-text em { font-size: 8px; font-style: normal; opacity: .85; }

/* 分档配色（类名与模板的 tier-xxx 对应） */
.level-medal.tier-bronze { background: #F5F5F7; border-color: #E6E7EB; color: #6B7280; }
.level-medal.tier-bronze .lm-crown { background: #E4E5EA; color: #8A8F9C; }
.level-medal.tier-silver { background: #EEF2FF; border-color: #D9E0FF; color: #4F46C7; }
.level-medal.tier-silver .lm-crown { background: #DDE3FF; color: #4F46C7; }
.level-medal.tier-gold { background: #FFF7E6; border-color: #FBE3AF; color: #B45309; }
.level-medal.tier-gold .lm-crown { background: #FDE9BC; color: #B45309; }
.level-medal.tier-diamond { background: #F3EEFF; border-color: #E0D4FF; color: #6D28D9; }
.level-medal.tier-diamond .lm-crown { background: #E7DBFF; color: #6D28D9; }
.level-medal.tier-crown { background: linear-gradient(135deg, #6D5CE7, #A855F7); border-color: transparent; color: #fff; }
.level-medal.tier-crown .lm-crown { background: rgba(255,255,255,.24); color: #fff; }

.progress-card { margin: 12px 14px 0; background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 12px 13px; }
.pc-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.pc-top b { font-size: 12px; font-weight: 700; }
.pc-foot { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 8px; }
.pc-foot .muted { line-height: 1.5; }
.pc-act { border: none; background: transparent; color: var(--brand); font-size: 11px; font-weight: 700; flex: none; padding: 0; }

.me-stats { display: flex; background: #fff; margin: 12px 14px; border: 1px solid var(--line-soft); border-radius: 11px; padding: 12px 0; }
.me-stat { flex: 1; text-align: center; border-right: 1px solid var(--line); cursor: pointer; }
.me-stat:last-child { border: none; }
.me-stat b { display: block; font-size: 15px; font-weight: 800; }
.me-stat span { font-size: 9px; color: var(--ink-3); }
.me-stat .brand { color: var(--brand); }
.menu { margin: 0 14px 12px; background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; overflow: hidden; }
.menu-item { display: flex; align-items: center; gap: 10px; padding: 12px 13px; border-bottom: 1px solid var(--line); font-size: 12px; font-weight: 600; cursor: pointer; }
.menu-item:last-child { border: none; }
.menu-item .icon { color: var(--brand); width: 17px; height: 17px; }
.menu-item .right { margin-left: auto; font-size: 10px; color: var(--ink-3); display: flex; align-items: center; gap: 3px; font-weight: 400; }
.menu-item .right .icon { width: 12px; height: 12px; color: var(--ink-3); }
</style>
