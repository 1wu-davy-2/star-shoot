<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import EmptyState from '@/components/EmptyState.vue'
import { communityApi } from '@/api/modules/community'
import { NOTICE_LEVEL_LABELS, NOTICE_LEVEL_TONES } from '@/constants/enums'

const router = useRouter()

const notices = ref([])
const loading = ref(true)
const failed = ref(false)
const expandedId = ref(null)

onMounted(load)

async function load() {
  loading.value = true
  failed.value = false
  try {
    const data = await communityApi.getNotices({ page_size: 50 })
    const items = Array.isArray(data) ? data : (data?.items || data?.results || [])
    notices.value = items
  } catch (e) {
    failed.value = true
    notices.value = []
  } finally {
    loading.value = false
  }
}

function toggle(id) {
  expandedId.value = expandedId.value === id ? null : id
}

/** 正文超过 3 行（约 90 字/3 段）才需要展开收起 */
function needFold(content) {
  const text = String(content || '')
  return text.length > 90 || text.split('\n').length > 3
}

function levelLabel(level) {
  return NOTICE_LEVEL_LABELS[level] || '普通'
}

function levelTone(level) {
  return NOTICE_LEVEL_TONES[level] || 'gray'
}

/** 后端时间可能是 ISO 字符串或时间戳，统一格式化为 YYYY-MM-DD HH:mm */
function formatTime(v) {
  if (!v) return ''
  const d = new Date(v)
  if (Number.isNaN(d.getTime())) return String(v)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push('/m/home')
}
</script>

<template>
  <div class="page page--plain">
    <div class="nav">
      <button class="nav-back" type="button" @click="goBack"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">平台公告</div>
    </div>

    <div v-if="loading" class="skeleton">
      <div v-for="i in 3" :key="i" class="sk-card">
        <i class="sk-line w40"></i>
        <i class="sk-line w90"></i>
        <i class="sk-line w70"></i>
      </div>
    </div>

    <EmptyState
      v-else-if="failed"
      icon="i-help"
      title="公告加载失败"
      description="请检查网络后重试"
    >
      <button class="btn btn-ghost btn-sm retry" type="button" @click="load">重新加载</button>
    </EmptyState>

    <EmptyState
      v-else-if="!notices.length"
      icon="i-bell"
      title="暂无公告"
      description="平台公告会在这里第一时间通知你"
    />

    <div v-else class="list">
      <article
        v-for="n in notices" :key="n.id" class="notice"
        :class="{ open: expandedId === n.id }"
        @click="toggle(n.id)"
      >
        <div class="n-head">
          <span class="tag" :class="levelTone(n.level)">{{ levelLabel(n.level) }}</span>
          <span v-if="n.is_pinned" class="pin">
            <svg class="icon"><use href="#i-star" /></svg>置顶
          </span>
          <span class="time">{{ formatTime(n.published_at || n.created_at) }}</span>
        </div>
        <h3>{{ n.title }}</h3>
        <p class="content">{{ n.content }}</p>
        <span v-if="needFold(n.content)" class="fold">{{ expandedId === n.id ? '收起' : '展开全文' }}</span>
      </article>
    </div>
  </div>
</template>

<style scoped>
.list { padding: 12px 14px 24px; display: flex; flex-direction: column; gap: 10px; }
.notice { background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 13px; box-shadow: var(--sh); cursor: pointer; }
.n-head { display: flex; align-items: center; gap: 6px; margin-bottom: 7px; }
.pin { display: inline-flex; align-items: center; gap: 2px; font-size: 9px; font-weight: 700; color: var(--accent); }
.pin .icon { width: 10px; height: 10px; }
.time { margin-left: auto; font-size: 9px; color: var(--ink-3); }
.notice h3 { font-size: 13px; font-weight: 700; line-height: 1.5; margin-bottom: 6px; }
.content {
  font-size: 11px; color: var(--ink-2); line-height: 1.75; word-break: break-word;
  display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;
}
.notice.open .content { -webkit-line-clamp: unset; overflow: visible; white-space: pre-wrap; }
.fold { display: inline-block; margin-top: 7px; font-size: 10px; font-weight: 700; color: var(--brand); }

.skeleton { padding: 12px 14px; display: flex; flex-direction: column; gap: 10px; }
.sk-card { background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 13px; display: flex; flex-direction: column; gap: 9px; }
.sk-line { height: 9px; border-radius: 5px; background: #EFF0F4; display: block; }
.sk-line.w40 { width: 40%; } .sk-line.w70 { width: 70%; } .sk-line.w90 { width: 90%; }
.retry { margin-top: 12px; }
</style>
