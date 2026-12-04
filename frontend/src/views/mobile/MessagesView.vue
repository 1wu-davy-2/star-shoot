<script setup>
/**
 * 消息页：会话列表。点击进入聊天详情页。
 * 数据来自 /api/v1/chat/conversations；空列表时自动与管理员建立一条演示会话。
 */
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import TabBar from '@/components/TabBar.vue'
import { chatApi } from '@/api/modules/chat'
import { mediaUrl } from '@/api/modules/user'

const router = useRouter()

const conversations = ref([])
const loading = ref(true)
const failed = ref(false)

function toast(m) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: m }))
}

function fmtTime(dt) {
  if (!dt) return ''
  const d = new Date(dt)
  if (Number.isNaN(d.getTime())) return String(dt)
  const now = new Date()
  const sameDay = d.toDateString() === now.toDateString()
  if (sameDay) {
    return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  }
  return `${d.getMonth() + 1}-${d.getDate()}`
}

function peerInitial(c) {
  return (c.peer_name || '?').slice(0, 1)
}

/** 对方头像（后端相对路径需转成可访问地址） */
function peerAvatar(c) {
  return mediaUrl(c.peer_avatar || '')
}

/** 头像右下角小角标：商家 / 官方 */
function roleBadge(c) {
  if (c.peer_role === 'merchant') return { text: '商', cls: 'merchant' }
  if (c.peer_role === 'admin') return { text: '官', cls: 'admin' }
  return null
}

/** 昵称后的角色标签 */
function roleTag(c) {
  if (c.peer_role === 'merchant') return { text: '商家', cls: 'merchant' }
  if (c.peer_role === 'admin') return { text: '官方', cls: 'admin' }
  return null
}

/** 等级分档配色，与社区 / 我的页一致 */
function levelTier(level) {
  const lv = Number(level) || 1
  if (lv >= 9) return 'tier-crown'
  if (lv >= 7) return 'tier-diamond'
  if (lv >= 5) return 'tier-gold'
  if (lv >= 3) return 'tier-silver'
  return 'tier-bronze'
}

const sorted = computed(() =>
  [...conversations.value].sort((a, b) => {
    if (b.unread !== a.unread) return b.unread - a.unread
    return new Date(b.last_message_at || 0) - new Date(a.last_message_at || 0)
  }),
)

async function fetchList() {
  loading.value = true
  failed.value = false
  try {
    const d = await chatApi.getConversations()
    conversations.value = Array.isArray(d) ? d : (d?.items || [])
  } catch (e) {
    failed.value = true
    toast(e?.message || '消息加载失败')
  } finally {
    loading.value = false
  }
}

function openChat(c) {
  router.push({ path: `/m/chat/${c.id}`, query: { from: 'messages' } })
}

onMounted(fetchList)
</script>

<template>
  <div class="page page--plain">
    <div class="nav">
      <div class="nav-title">消息</div>
    </div>

    <div v-if="loading" class="state">加载中…</div>
    <div v-else-if="failed" class="state">
      加载失败
      <button type="button" class="retry" @click="fetchList">重试</button>
    </div>
    <div v-else-if="!sorted.length" class="state">
      暂无沟通记录<br />
      <span class="sub">报名任务后可与商家沟通；管理员也会通过这里联系你</span>
    </div>

    <div v-else class="conv-list">
      <div v-for="c in sorted" :key="c.id" class="conv" role="button" tabindex="0" @click="openChat(c)">
        <div class="avatar">
          <img v-if="peerAvatar(c)" :src="peerAvatar(c)" :alt="c.peer_name" />
          <span v-else>{{ peerInitial(c) }}</span>
          <!-- 角色角标：商家 / 官方 -->
          <i v-if="roleBadge(c)" class="role-badge" :class="roleBadge(c).cls">{{ roleBadge(c).text }}</i>
        </div>
        <div class="info">
          <div class="row1">
            <div class="name-line">
              <b>{{ c.peer_name || '星拍用户' }}</b>
              <span v-if="roleTag(c)" class="role-tag" :class="roleTag(c).cls">{{ roleTag(c).text }}</span>
              <span v-if="c.peer_level" class="lv-tag" :class="levelTier(c.peer_level)">Lv{{ c.peer_level }}</span>
            </div>
            <span class="time">{{ fmtTime(c.last_message_at) }}</span>
          </div>
          <div class="row2">
            <span class="last">{{ c.last_message || '（暂无消息，点此开始沟通）' }}</span>
            <i v-if="c.unread" class="unread">{{ c.unread > 99 ? '99+' : c.unread }}</i>
          </div>
        </div>
      </div>
    </div>

    <TabBar />
  </div>
</template>

<style scoped>
.nav { height: 50px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; padding: 0 14px; position: sticky; top: 0; z-index: 15; }
.nav-title { font-size: 16px; font-weight: 800; }
.state { text-align: center; color: var(--ink-3); font-size: 12px; padding: 90px 20px; line-height: 1.8; }
.state .sub { font-size: 10px; color: var(--ink-3); }
.retry { margin-top: 10px; border: 1px solid var(--line); background: #fff; border-radius: 8px; padding: 6px 18px; font-size: 12px; cursor: pointer; }
.conv-list { padding: 8px 0 90px; }
.conv { display: flex; align-items: center; gap: 11px; padding: 12px 14px; cursor: pointer; }
.conv:active { background: #F5F6F8; }
.avatar { position: relative; width: 44px; height: 44px; border-radius: 12px; background: linear-gradient(135deg, #D8E3FF, #C4D2F5); color: var(--brand); display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 16px; flex: none; overflow: visible; }
.avatar img { width: 100%; height: 100%; object-fit: cover; border-radius: 12px; }
.avatar > span { width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; border-radius: 12px; overflow: hidden; }
/* 角色角标 */
.role-badge {
  position: absolute; right: -3px; bottom: -3px; width: 17px; height: 17px;
  border-radius: 50%; font-size: 9px; font-weight: 700; font-style: normal;
  display: flex; align-items: center; justify-content: center;
  border: 1.5px solid #fff; color: #fff;
}
.role-badge.merchant { background: #4F46C7; }
.role-badge.admin { background: #E8603C; }

.info { flex: 1; min-width: 0; }
.row1 { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.name-line { display: flex; align-items: center; gap: 5px; min-width: 0; }
.row1 b { font-size: 13px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.role-tag { font-size: 9px; font-weight: 700; padding: 1px 5px; border-radius: 4px; flex: none; }
.role-tag.merchant { background: #EEF2FF; color: #4F46C7; }
.role-tag.admin { background: #FDECE7; color: #E8603C; }
.lv-tag { font-size: 9px; font-weight: 700; padding: 1px 5px; border-radius: 4px; flex: none; }
.lv-tag.tier-bronze { background: #F0F1F3; color: #6B7280; }
.lv-tag.tier-silver { background: #EEF2FF; color: #4F46C7; }
.lv-tag.tier-gold { background: #FFF7E6; color: #B45309; }
.lv-tag.tier-diamond { background: #F3EEFF; color: #6D28D9; }
.lv-tag.tier-crown { background: linear-gradient(135deg, #6D5CE7, #A855F7); color: #fff; }
.time { font-size: 9px; color: var(--ink-3); flex: none; }
.row2 { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 3px; }
.last { font-size: 11px; color: var(--ink-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.unread { flex: none; min-width: 16px; height: 16px; background: var(--accent); color: #fff; font-size: 9px; font-weight: 700; border-radius: 8px; display: flex; align-items: center; justify-content: center; padding: 0 4px; font-style: normal; }
</style>
