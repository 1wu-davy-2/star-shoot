<script setup>
import { computed, onMounted, ref } from 'vue'
import { http } from '@/api/client'
import { labelOf, TASK_CATEGORY_LABELS } from '@/constants/enums'
import { chatApi } from '@/api/modules/chat'

/**
 * 管理端 · 任务审核
 * 列表读取 GET /tasks/tasks?status=pending_review
 * 审核调用 POST /tasks/tasks/{id}/review  {approved, note}
 */
const rows = ref([])
const loading = ref(false)
const statusFilter = ref('pending_review')
const keyword = ref('')
const dialog = ref(null) // { task, approved }
const note = ref('')
const submitting = ref(false)

const TABS = [
  { value: 'pending_review', label: '待审核' },
  { value: 'recruiting', label: '已通过' },
  { value: 'closed', label: '已驳回' },
  { value: '', label: '全部' },
]

const filtered = computed(() => {
  const k = keyword.value.trim()
  if (!k) return rows.value
  return rows.value.filter(
    (r) => (r.title || '').includes(k) || String(r.id) === k,
  )
})

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

async function fetchRows() {
  loading.value = true
  try {
    const params = {}
    if (statusFilter.value) params.status = statusFilter.value
    const data = await http.get('/tasks/tasks', params)
    rows.value = Array.isArray(data) ? data : (data?.items || data?.results || [])
  } catch (e) {
    toast(e?.message || '任务列表加载失败')
  } finally {
    loading.value = false
  }
}

function setStatus(v) {
  statusFilter.value = v
  fetchRows()
}

function openReview(task, approved) {
  dialog.value = { task, approved }
  note.value = ''
}

async function submitReview() {
  if (!dialog.value) return
  const { task, approved } = dialog.value
  if (!approved && !note.value.trim()) {
    toast('驳回需要填写原因')
    return
  }
  submitting.value = true
  try {
    await http.post(
      `/tasks/tasks/${task.id}/review`,
      { approved, note: note.value.trim() },
      { skipRetry: true },
    )
    toast(approved ? '已审核通过，任务进入招募' : '已驳回该任务')
    dialog.value = null
    await fetchRows()
  } catch (e) {
    toast(e?.message || '审核失败')
  } finally {
    submitting.value = false
  }
}

/** 联系商家：管理员与商家建立会话并进入聊天页 */
async function contactMerchant(row) {
  const uid = row.user?.id || row.user
  if (!uid) { toast('商家信息加载中'); return }
  try {
    const conv = await chatApi.openConversation({ peer_id: uid, task_id: row.id })
    window.location.href = `/m/chat/${conv.id}`
  } catch (e) {
    toast(e?.message || '发起沟通失败')
  }
}

function fmt(dt) {
  if (!dt) return '—'
  const d = new Date(dt)
  if (Number.isNaN(d.getTime())) return String(dt)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

onMounted(fetchRows)
</script>

<template>
  <div class="task-review">
    <div class="page-head">
      <div>
        <h1>任务审核</h1>
        <p>审核商家发布的寄拍任务，通过后进入招募；所有操作写入修改日志</p>
      </div>
      <button class="btn btn-outline" type="button" @click="fetchRows">刷新</button>
    </div>

    <div class="filterbar">
      <div class="tabs">
        <button
          v-for="t in TABS" :key="t.label" type="button"
          class="tab" :class="{ active: statusFilter === t.value }"
          @click="setStatus(t.value)"
        >{{ t.label }}</button>
      </div>
      <div class="spacer"></div>
      <div class="search">
        <svg class="icon"><use href="#i-search" /></svg>
        <input v-model="keyword" type="search" placeholder="搜索任务标题 / ID" />
      </div>
    </div>

    <div class="card table-wrap">
      <table>
        <thead>
          <tr>
            <th>任务</th><th>品类</th><th>类型</th><th>佣金</th>
            <th>商家</th><th>提交时间</th><th>状态</th><th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading">
            <td colspan="8" class="empty">加载中…</td>
          </tr>
          <tr v-else-if="!filtered.length">
            <td colspan="8" class="empty">暂无任务</td>
          </tr>
          <tr v-for="t in filtered" :key="t.id">
            <td>
              <div class="cell-main">
                <div class="thumb">
                  <img v-if="t.cover_url" :src="t.cover_url" :alt="t.title" loading="lazy" />
                  <svg v-else class="icon"><use href="#i-list" /></svg>
                </div>
                <div>
                  <b>{{ t.title }}</b>
                  <span>#{{ t.id }}</span>
                </div>
              </div>
            </td>
            <td>{{ labelOf(TASK_CATEGORY_LABELS, t.category, t.category) }}</td>
            <td>{{ t.type_label || (t.type === 'gift' ? '赠拍' : '寄拍') }}</td>
            <td><b class="money">¥{{ t.commission }}</b></td>
            <td>{{ t.user?.phone ? t.user.phone.slice(-4).padStart(11, '*') : '—' }}</td>
            <td>{{ fmt(t.created_at) }}</td>
            <td>
              <span class="tag" :class="{
                b: t.status === 'pending_review',
                g: t.status === 'recruiting',
                gray: t.status === 'closed',
              }">{{ t.status_label || t.status }}</span>
            </td>
            <td>
              <div v-if="t.status === 'pending_review'" class="op">
                <button type="button" class="link ok" @click="openReview(t, true)">通过</button>
                <button type="button" class="link no" @click="openReview(t, false)">驳回</button>
              </div>
              <button v-else-if="t.status === 'recruiting'" type="button" class="link ok" @click="contactMerchant(t)">联系商家</button>
              <span v-else class="muted">已处理</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 审核弹窗 -->
    <div v-if="dialog" class="mask" @click.self="dialog = null">
      <div class="dialog">
        <h3>{{ dialog.approved ? '审核通过' : '驳回任务' }}</h3>
        <p class="dlg-sub">{{ dialog.task.title }}</p>
        <label class="dlg-label">
          {{ dialog.approved ? '审核备注（选填）' : '驳回原因（必填）' }}
        </label>
        <textarea
          v-model="note" rows="3"
          :placeholder="dialog.approved ? '如：内容合规，通过' : '如：佣金设置异常，请调整后重新提交'"
        />
        <div class="dlg-actions">
          <button class="btn btn-outline" type="button" @click="dialog = null">取消</button>
          <button
            class="btn" :class="dialog.approved ? 'btn-primary' : 'btn-danger'"
            type="button" :disabled="submitting" @click="submitReview"
          >{{ submitting ? '提交中…' : (dialog.approved ? '确认通过' : '确认驳回') }}</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.task-review { width: 100%; }
.page-head { display: flex; align-items: flex-end; justify-content: space-between; margin-bottom: 18px; }
.page-head h1 { font-size: 22px; font-weight: 800; margin: 0 0 4px; }
.page-head p { margin: 0; font-size: 12px; color: var(--ink-3); }

.filterbar { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; flex-wrap: wrap; }
.tabs { display: flex; gap: 4px; background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 4px; }
.tab { border: none; background: transparent; padding: 7px 13px; border-radius: 7px; font-size: 12px; font-weight: 600; color: var(--ink-2); cursor: pointer; }
.tab.active { background: var(--brand); color: #fff; }
.spacer { flex: 1; }
.search { display: flex; align-items: center; gap: 7px; background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 0 12px; height: 36px; width: 220px; }
.search input { border: none; outline: none; font-size: 12px; width: 100%; background: transparent; }
.search .icon { width: 15px; height: 15px; color: var(--ink-3); }

.card { background: #fff; border: 1px solid var(--line); border-radius: var(--r); box-shadow: var(--sh); }
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th { text-align: left; padding: 12px 14px; background: #FAFAFC; color: var(--ink-3); font-size: 11px; font-weight: 600; white-space: nowrap; border-bottom: 1px solid var(--line); }
td { padding: 12px 14px; border-bottom: 1px solid #F3F4F8; }
tbody tr:last-child td { border-bottom: none; }
tbody tr:hover { background: #FBFAFF; }
.cell-main { display: flex; align-items: center; gap: 10px; }
.thumb { width: 40px; height: 40px; border-radius: 8px; background: #F2F3F6; display: flex; align-items: center; justify-content: center; overflow: hidden; flex: none; }
.thumb img { width: 100%; height: 100%; object-fit: cover; }
.thumb .icon { width: 18px; height: 18px; color: var(--ink-3); }
.cell-main b { display: block; font-size: 12px; }
.cell-main span { font-size: 10px; color: var(--ink-3); }
.money { color: var(--accent); }
.tag { display: inline-block; font-size: 10px; padding: 3px 8px; border-radius: 5px; font-weight: 700; }
.tag.b { background: var(--brand-soft); color: var(--brand); }
.tag.g { background: var(--success-soft, #E6F6EF); color: var(--success, #0E9F6E); }
.tag.gray { background: #F2F3F6; color: var(--ink-2); }
.op { display: flex; gap: 8px; }
.link { border: none; background: transparent; font-size: 11px; font-weight: 700; cursor: pointer; padding: 3px 6px; border-radius: 5px; }
.link.ok { background: #E6F6EF; color: #0E9F6E; }
.link.no { background: #FEF0F0; color: #DC2626; }
.muted { color: var(--ink-3); font-size: 11px; }
.btn { border: none; border-radius: 9px; padding: 9px 16px; font-size: 12px; font-weight: 700; cursor: pointer; }
.btn-primary { background: var(--brand); color: #fff; }
.btn-danger { background: #DC2626; color: #fff; }
.btn-outline { background: #fff; border: 1px solid var(--line); color: var(--ink-2); }
.btn:disabled { opacity: .6; cursor: not-allowed; }
.empty { text-align: center; color: var(--ink-3); padding: 40px 0; }

.mask { position: fixed; inset: 0; background: rgba(26, 29, 41, .45); display: flex; align-items: center; justify-content: center; z-index: 80; }
.dialog { width: 420px; max-width: calc(100vw - 32px); background: #fff; border-radius: 14px; padding: 20px; }
.dialog h3 { margin: 0 0 4px; font-size: 16px; }
.dlg-sub { margin: 0 0 14px; font-size: 12px; color: var(--ink-3); }
.dlg-label { display: block; font-size: 12px; font-weight: 700; margin-bottom: 6px; }
.dialog textarea { width: 100%; border: 1px solid var(--line); border-radius: 9px; padding: 10px; font-size: 12px; font-family: inherit; outline: none; resize: vertical; }
.dialog textarea:focus { border-color: var(--brand); }
.dlg-actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 16px; }
</style>
