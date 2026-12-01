<script setup>
/**
 * 聊天详情页：与某位用户的一对一沟通。
 * 进入时标记已读；每 4 秒增量拉取新消息；底部固定输入框发送。
 */
import { nextTick, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { chatApi } from '@/api/modules/chat'

const route = useRoute()
const router = useRouter()
const convId = route.params.id

const peerName = ref('沟通中')
const peerRole = ref('')
const messages = ref([])
const draft = ref('')
const loading = ref(true)
const sending = ref(false)
const listEl = ref(null)

let pollTimer = null
let lastId = 0

const ROLE_LABEL = { talent: '达人', merchant: '商家', admin: '平台', freelancer: '自由职业', other: '' }

function toast(m) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: m }))
}

function scrollToBottom() {
  nextTick(() => {
    window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' })
  })
}

function fmtTime(dt) {
  if (!dt) return ''
  const d = new Date(dt)
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

async function fetchAll() {
  const d = await chatApi.getMessages(convId)
  messages.value = Array.isArray(d) ? d : (d?.items || [])
  lastId = messages.value.length ? messages.value[messages.value.length - 1].id : 0
  scrollToBottom()
}

async function pollNew() {
  try {
    const d = await chatApi.getMessages(convId, lastId ? { after_id: lastId } : {})
    const items = Array.isArray(d) ? d : (d?.items || [])
    for (const m of items) {
      messages.value.push(m)
      lastId = Math.max(lastId, m.id)
    }
    if (items.length) {
      chatApi.markRead(convId).catch(() => {})
      scrollToBottom()
    }
  } catch { /* 轮询失败静默，下一轮重试 */ }
}

async function send() {
  const content = draft.value.trim()
  if (!content || sending.value) return
  sending.value = true
  try {
    const m = await chatApi.sendMessage(convId, content)
    messages.value.push(m)
    lastId = Math.max(lastId, m.id)
    draft.value = ''
    scrollToBottom()
  } catch (e) {
    toast(e?.message || '发送失败，请重试')
  } finally {
    sending.value = false
  }
}

onMounted(async () => {
  try {
    await fetchAll()
    const convs = await chatApi.getConversations()
    const list = Array.isArray(convs) ? convs : (convs?.items || [])
    const cur = list.find((x) => String(x.id) === String(convId))
    if (cur) {
      peerName.value = cur.peer_name || '星拍用户'
      peerRole.value = ROLE_LABEL[cur.peer_role] || ''
    }
    chatApi.markRead(convId).catch(() => {})
    pollTimer = setInterval(pollNew, 4000)
  } catch (e) {
    toast(e?.message || '会话加载失败')
    loading.value = false
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<template>
  <div class="page page--plain chat-page">
    <div class="nav">
      <button class="nav-back" type="button" @click="router.push('/m/messages')">
        <svg class="icon"><use href="#i-back" /></svg>
      </button>
      <div class="nav-title">
        {{ peerName }}
        <span v-if="peerRole" class="role">{{ peerRole }}</span>
      </div>
    </div>

    <div ref="listEl" class="msg-area">
      <div v-if="loading" class="state">加载中…</div>
      <div v-else-if="!messages.length" class="state">暂无消息，打个招呼吧～</div>
      <div
        v-for="m in messages" :key="m.id"
        class="bubble-row" :class="{ mine: m.mine }"
      >
        <div class="bubble">
          <p>{{ m.content }}</p>
          <span class="time">{{ fmtTime(m.created_at) }}</span>
        </div>
      </div>
    </div>

    <div class="composer">
      <input
        v-model="draft" type="text" maxlength="2000"
        placeholder="输入消息…" @keydown.enter="send"
      />
      <button type="button" :disabled="sending || !draft.trim()" @click="send">发送</button>
    </div>
  </div>
</template>

<style scoped>
.chat-page { display: flex; flex-direction: column; height: 100vh; padding-bottom: 0; }
.nav { height: 52px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; padding: 0 14px; gap: 10px; position: sticky; top: 0; z-index: 15; flex: none; }
.nav-back { width: 32px; height: 32px; border: none; background: transparent; display: flex; align-items: center; justify-content: center; cursor: pointer; color: var(--ink-2); border-radius: 8px; }
.nav-title { font-size: 15px; font-weight: 700; display: flex; align-items: center; gap: 6px; }
.role { font-size: 10px; color: var(--brand); background: var(--brand-soft); padding: 2px 6px; border-radius: 5px; font-weight: 600; }
.msg-area { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
.state { text-align: center; color: var(--ink-3); font-size: 12px; padding: 60px 0; }
.bubble-row { display: flex; }
.bubble-row.mine { justify-content: flex-end; }
.bubble { max-width: 76%; background: #fff; border: 1px solid var(--line); border-radius: 4px 14px 14px 14px; padding: 9px 12px; }
.bubble p { margin: 0; font-size: 13px; line-height: 1.6; word-break: break-word; }
.bubble .time { display: block; font-size: 9px; color: var(--ink-3); margin-top: 4px; text-align: right; }
.bubble-row.mine .bubble { background: var(--brand); border-color: var(--brand); border-radius: 14px 4px 14px 14px; }
.bubble-row.mine .bubble p { color: #fff; }
.bubble-row.mine .bubble .time { color: rgba(255, 255, 255, .75); }
.composer { flex: none; display: flex; gap: 9px; padding: 10px 14px 14px; background: #fff; border-top: 1px solid var(--line); padding-bottom: calc(14px + env(safe-area-inset-bottom)); }
.composer input { flex: 1; height: 42px; border: 1px solid var(--line); border-radius: 21px; padding: 0 16px; font-size: 13px; outline: none; font-family: inherit; }
.composer input:focus { border-color: var(--brand); }
.composer button { border: none; background: var(--brand); color: #fff; border-radius: 21px; padding: 0 20px; font-size: 13px; font-weight: 700; cursor: pointer; font-family: inherit; }
.composer button:disabled { opacity: .5; cursor: not-allowed; }
</style>
