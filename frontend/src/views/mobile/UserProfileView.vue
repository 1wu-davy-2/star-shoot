<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { userApi, mediaUrl } from '@/api/modules/user'
import { chatApi } from '@/api/modules/chat'
import { TASK_CATEGORY_LABELS, ORDER_STATUS_LABELS, labelOf } from '@/constants/enums'

/**
 * 用户公开主页
 * 数据来源：GET /api/v1/accounts/users/{id}
 * 展示：头像 / 昵称 / 等级勋章 / 加入时间 / 近期社区分享 / 最近 5 条报名
 */

const route = useRoute()
const router = useRouter()
const userId = route.params.id

const data = ref(null)
const loading = ref(true)
const errorText = ref('')
const chatting = ref(false)

const AVATAR_BG = ['#F3E4E8', '#E4EDF8', '#EDEAF8', '#E6F1EC', '#F9E9E4']

const nickname = computed(() => data.value?.nickname || '星拍用户')
const initial = computed(() => nickname.value.slice(0, 1))
const avatarUrl = computed(() => mediaUrl(data.value?.avatar_url || ''))
const avatarBg = computed(() => AVATAR_BG[(Number(userId) || 0) % AVATAR_BG.length])

const level = computed(() => Number(data.value?.level) || 1)
const levelName = computed(() => data.value?.level_name || '')
const tier = computed(() => {
  const lv = level.value
  if (lv >= 9) return 'tier-crown'
  if (lv >= 7) return 'tier-diamond'
  if (lv >= 5) return 'tier-gold'
  if (lv >= 3) return 'tier-silver'
  return 'tier-bronze'
})

const joinedText = computed(() => {
  const v = data.value?.date_joined
  if (!v) return '—'
  const d = new Date(v)
  if (Number.isNaN(d.getTime())) return String(v).slice(0, 10)
  return `${d.getFullYear()} 年 ${d.getMonth() + 1} 月加入`
})

const roleLabel = computed(() => ({ talent: '达人', merchant: '商家', admin: '管理员' }[data.value?.role] || '用户'))

const posts = computed(() => data.value?.posts || [])
const applications = computed(() => data.value?.applications || [])
const isSelf = computed(() => !!data.value?.is_self)

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

function formatTime(v) {
  if (!v) return ''
  const d = new Date(v)
  if (Number.isNaN(d.getTime())) return String(v).slice(0, 10)
  const diff = Date.now() - d.getTime()
  if (diff < 60 * 1000) return '刚刚'
  if (diff < 60 * 60 * 1000) return `${Math.floor(diff / 60000)} 分钟前`
  if (diff < 24 * 60 * 60 * 1000) return `${Math.floor(diff / 3600000)} 小时前`
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getMonth() + 1}-${p(d.getDate())}`
}

function formatDate(v) {
  if (!v) return ''
  const d = new Date(v)
  if (Number.isNaN(d.getTime())) return String(v).slice(0, 10)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

/** 帖子图片：只保留能构成有效地址的项（过滤 'a.jpg' 这类脏演示数据） */
function postImages(p) {
  const imgs = Array.isArray(p.images) ? p.images : []
  return imgs
    .map((img) => {
      const raw = typeof img === 'string' ? img : (img?.url || '')
      if (!raw) return ''
      // 相对路径必须以 / 开头才可能是有效资源
      if (!/^(https?:|data:|blob:|\/)/i.test(raw)) return ''
      return mediaUrl(raw)
    })
    .filter(Boolean)
}

/** 报名状态 → 语义色（与任务状态对齐） */
function appTone(status) {
  if (status === 'accepted') return 'g'
  if (status === 'rejected') return 'r'
  return 'y'
}

async function load() {
  loading.value = true
  errorText.value = ''
  try {
    data.value = await userApi.getPublicUser(userId)
  } catch (e) {
    errorText.value = e?.message || '用户信息加载失败'
  } finally {
    loading.value = false
  }
}

/** 私信：与当前用户开启会话 */
async function startChat() {
  if (isSelf.value) {
    toast('这是你自己的主页')
    return
  }
  if (chatting.value) return
  chatting.value = true
  try {
    const conv = await chatApi.openConversation({ peer_id: Number(userId) })
    router.push({ path: `/m/chat/${conv.id}`, query: { from: 'user', userId: String(userId) } })
  } catch (e) {
    toast(e?.message || '发起聊天失败，请稍后重试')
  } finally {
    chatting.value = false
  }
}

/** 自己的主页：把「发消息」换成「编辑我的资料」 */
function goEditProfile() {
  router.push('/m/onboarding/basic')
}

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push('/m/community')
}

onMounted(load)
</script>

<template>
  <div class="page page--plain user-page">
    <div class="nav">
      <button class="nav-back" type="button" @click="goBack"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">用户主页</div>
    </div>

    <div v-if="loading" class="state">加载中…</div>
    <div v-else-if="errorText" class="state">
      {{ errorText }}
      <button class="retry" type="button" @click="load">重试</button>
    </div>

    <template v-else>
      <!-- 头部：头像 + 昵称 + 等级勋章 -->
      <div class="hero">
        <div class="hero-av" :style="avatarUrl ? {} : { background: avatarBg }">
          <img v-if="avatarUrl" :src="avatarUrl" :alt="nickname" />
          <span v-else>{{ initial }}</span>
        </div>
        <div class="hero-info">
          <div class="hi-top">
            <b>{{ nickname }}</b>
            <span class="hero-medal" :class="tier">
              <svg class="icon"><use href="#i-star" /></svg>
              Lv{{ level }} {{ levelName }}
            </span>
          </div>
          <div class="hi-sub">
            <span class="role">{{ roleLabel }}</span>
            <span>{{ joinedText }}</span>
          </div>
        </div>
      </div>

      <!-- 数据条 -->
      <div class="stats">
        <div class="stat"><b>{{ data.completed_orders }}</b><span>完成单数</span></div>
        <div class="stat"><b>{{ data.post_count }}</b><span>社区分享</span></div>
        <div class="stat"><b>{{ data.credit_score }}</b><span>信用分</span></div>
      </div>

      <div class="chat-row">
        <button
          v-if="isSelf"
          class="btn btn-line chat-btn chat-btn--self"
          type="button"
          @click="goEditProfile"
        >
          <svg class="icon"><use href="#i-edit" /></svg>
          编辑我的资料
        </button>
        <button v-else class="btn btn-p chat-btn" type="button" :disabled="chatting" @click="startChat">
          <svg class="icon"><use href="#i-chat" /></svg>
          {{ chatting ? '打开中…' : '发消息' }}
        </button>
      </div>

      <!-- 近期社区分享 -->
      <div class="sec-head">
        <b>近期社区分享</b>
        <div class="sh-right">
          <span class="muted">{{ posts.length }} 条</span>
          <button
            v-if="isSelf"
            class="mini-chat mini-chat--self"
            type="button"
            disabled
            title="这是你自己的主页，不能和自己聊天"
          >
            <svg class="icon"><use href="#i-user" /></svg>
            我的主页
          </button>
          <button v-else class="mini-chat" type="button" :disabled="chatting" @click="startChat">
            <svg class="icon"><use href="#i-chat" /></svg>
            {{ chatting ? '打开中…' : '去聊天' }}
          </button>
        </div>
      </div>

      <div v-if="!posts.length" class="empty-box">还没有公开的社区分享</div>
      <div v-else class="post-list">
        <div v-for="p in posts" :key="p.id" class="mini-post" @click="router.push(`/m/community/${p.id}`)">
          <p class="mp-content">{{ p.title || p.content }}</p>
          <div v-if="postImages(p).length" class="mp-imgs">
            <div v-for="(img, i) in postImages(p).slice(0, 3)" :key="i" class="mp-img">
              <img :src="img" alt="帖子图片" loading="lazy" />
            </div>
          </div>
          <div class="mp-foot">
            <span>{{ p.category_display }}</span>
            <span>♥ {{ p.like_count }} · 💬 {{ p.comment_count }} · {{ formatTime(p.created_at) }}</span>
          </div>
        </div>
      </div>

      <!-- 最近报名（5 条） -->
      <div class="sec-head">
        <b>最近申请的单子</b>
        <span class="muted">最近 5 条</span>
      </div>

      <div v-if="!applications.length" class="empty-box">暂无报名记录</div>
      <div v-else class="app-list">
        <div v-for="a in applications" :key="a.id" class="app-item">
          <div class="ai-main">
            <b>{{ a.task?.title || '任务' }}</b>
            <span>{{ labelOf(TASK_CATEGORY_LABELS, a.task?.category) }} · ¥{{ a.task?.commission }}</span>
          </div>
          <div class="ai-right">
            <span class="tag" :class="appTone(a.status)">{{ a.status_label }}</span>
            <em>{{ formatDate(a.applied_at) }}</em>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.nav { height: 50px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; padding: 0 14px; gap: 10px; position: sticky; top: 0; z-index: 15; }
.nav-back { width: 32px; height: 32px; border: none; background: transparent; display: flex; align-items: center; justify-content: center; cursor: pointer; color: var(--ink-2); border-radius: 8px; }
.nav-title { font-size: 15px; font-weight: 700; }

.state { text-align: center; color: var(--ink-3); font-size: 12px; padding: 40px 14px; }
.retry { margin-left: 8px; border: none; background: none; color: var(--brand); font-size: 12px; font-weight: 700; cursor: pointer; }

/* 头部 */
.hero { background: #fff; padding: 20px 16px; display: flex; align-items: center; gap: 14px; }
.hero-av { width: 64px; height: 64px; border-radius: 50%; flex: none; overflow: hidden; display: flex; align-items: center; justify-content: center; font-size: 24px; font-weight: 700; color: #A85C74; }
.hero-av img { width: 100%; height: 100%; object-fit: cover; }
.hero-info { flex: 1; min-width: 0; }
.hi-top { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.hi-top b { font-size: 18px; font-weight: 800; }
.hero-medal { display: inline-flex; align-items: center; gap: 3px; font-size: 10px; font-weight: 700; padding: 3px 8px; border-radius: 12px; border: 1px solid transparent; }
.hero-medal .icon { width: 10px; height: 10px; }
.hero-medal.tier-bronze { background: #F5F5F7; border-color: #E6E7EB; color: #6B7280; }
.hero-medal.tier-silver { background: #EEF2FF; border-color: #D9E0FF; color: #4F46C7; }
.hero-medal.tier-gold { background: #FFF7E6; border-color: #FBE3AF; color: #B45309; }
.hero-medal.tier-diamond { background: #F3EEFF; border-color: #E0D4FF; color: #6D28D9; }
.hero-medal.tier-crown { background: linear-gradient(135deg, #6D5CE7, #A855F7); color: #fff; }
.hi-sub { display: flex; align-items: center; gap: 8px; margin-top: 6px; font-size: 11px; color: var(--ink-3); }
.hi-sub .role { background: var(--brand-soft); color: var(--brand); font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 5px; }

/* 数据条 */
.stats { display: flex; gap: 9px; margin: 12px 14px; }
.stat { flex: 1; background: #fff; border: 1px solid var(--line-soft); border-radius: 10px; padding: 12px 8px; text-align: center; }
.stat b { display: block; font-size: 17px; font-weight: 800; }
.stat span { font-size: 9px; color: var(--ink-3); }

/* 发消息 */
.chat-row { padding: 0 14px 4px; }
.chat-btn { width: 100%; display: flex; align-items: center; justify-content: center; gap: 6px; padding: 11px; font-size: 13px; }
.chat-btn .icon { width: 15px; height: 15px; }
.chat-btn:disabled { opacity: .6; }
.chat-btn--self { color: var(--ink-2); font-weight: 700; }

/* 区块标题 */
.sec-head { display: flex; align-items: center; justify-content: space-between; padding: 18px 16px 9px; }
.sec-head b { font-size: 13px; font-weight: 800; }
.sec-head .muted { font-size: 10px; color: var(--ink-3); }
.sh-right { display: flex; align-items: center; gap: 10px; }
.mini-chat {
  display: inline-flex; align-items: center; gap: 4px;
  border: 1px solid var(--brand); background: var(--brand-soft); color: var(--brand);
  font-size: 10px; font-weight: 700; padding: 4px 10px; border-radius: 12px;
  cursor: pointer; font-family: inherit;
}
.mini-chat .icon { width: 11px; height: 11px; }
.mini-chat:active { opacity: .7; }
.mini-chat:disabled { opacity: .5; }
/* 自己的主页：占位保留，置灰不可点 */
.mini-chat--self { border-color: var(--line); background: #F2F3F6; color: var(--ink-3); cursor: default; }
.mini-chat--self:disabled { opacity: 1; }

.empty-box { margin: 0 14px; background: #fff; border: 1px dashed var(--line); border-radius: 11px; padding: 22px; text-align: center; font-size: 11px; color: var(--ink-3); }

/* 帖子 */
.post-list { padding: 0 14px; display: flex; flex-direction: column; gap: 8px; }
.mini-post { background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 12px; cursor: pointer; }
.mini-post:active { background: #FBFAFF; }
.mp-content { font-size: 12px; line-height: 1.65; color: var(--ink-2); margin: 0 0 8px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.mp-imgs { display: flex; gap: 5px; margin-bottom: 8px; }
.mp-img { width: 62px; height: 62px; border-radius: 7px; overflow: hidden; background: #F2F3F6; flex: none; }
.mp-img img { width: 100%; height: 100%; object-fit: cover; }
.mp-foot { display: flex; justify-content: space-between; font-size: 9px; color: var(--ink-3); }

/* 报名 */
.app-list { padding: 0 14px; display: flex; flex-direction: column; gap: 7px; }
.app-item { background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 11px 12px; display: flex; align-items: center; gap: 10px; }
.ai-main { flex: 1; min-width: 0; }
.ai-main b { font-size: 12px; display: block; margin-bottom: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ai-main span { font-size: 10px; color: var(--ink-3); }
.ai-right { text-align: right; flex: none; }
.ai-right em { display: block; font-size: 9px; color: var(--ink-3); font-style: normal; margin-top: 3px; }
.tag { display: inline-block; font-size: 9px; font-weight: 700; padding: 2px 6px; border-radius: 4px; }
.tag.y { background: #FFF3E6; color: #D97706; }
.tag.g { background: #E8F7EE; color: #15803D; }
.tag.r { background: #FDECEC; color: #DC2626; }
</style>
