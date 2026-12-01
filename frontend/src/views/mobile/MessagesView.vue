<script setup>
/**
 * 消息页：会话列表。点击进入聊天详情页。
 * 数据来自 /api/v1/chat/conversations；空列表时自动与管理员建立一条演示会话。
 */
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import TabBar from '@/components/TabBar.vue'
import { chatApi } from '@/api/modules/chat'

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
  router.push(`/m/chat/${c.id}`)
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
          <img v-if="c.peer_avatar" :src="c.peer_avatar" :alt="c.peer_name" />
          <span v-else>{{ peerInitial(c) }}</span>
        </div>
        <div class="info">
          <div class="row1">
            <b>{{ c.peer_name || '星拍用户' }}</b>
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
.avatar { width: 44px; height: 44px; border-radius: 12px; background: linear-gradient(135deg, #D8E3FF, #C4D2F5); color: var(--brand); display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 16px; flex: none; overflow: hidden; }
.avatar img { width: 100%; height: 100%; object-fit: cover; }
.info { flex: 1; min-width: 0; }
.row1 { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.row1 b { font-size: 13px; }
.time { font-size: 9px; color: var(--ink-3); flex: none; }
.row2 { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 3px; }
.last { font-size: 11px; color: var(--ink-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.unread { flex: none; min-width: 16px; height: 16px; background: var(--accent); color: #fff; font-size: 9px; font-weight: 700; border-radius: 8px; display: flex; align-items: center; justify-content: center; padding: 0 4px; font-style: normal; }
</style>
