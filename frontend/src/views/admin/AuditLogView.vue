<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { opsApi } from '@/api/modules/ops'

/**
 * 管理端 · 修改日志（审计日志）
 * 内嵌于 OverviewView 的内容区，通过侧边栏「修改日志」切换，不独占路由。
 */
function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

const TARGET_TYPES = [
  { value: 'task', label: '任务' },
  { value: 'application', label: '报名' },
  { value: 'order', label: '订单' },
  { value: 'notice', label: '公告' },
  { value: 'user', label: '用户' },
]

const ACTIONS = [
  { value: 'create', label: '新建', tone: 'b' },
  { value: 'update', label: '修改', tone: 'b' },
  { value: 'delete', label: '删除', tone: 'r' },
  { value: 'review', label: '审核', tone: 'y' },
  { value: 'approve', label: '通过', tone: 'g' },
  { value: 'reject', label: '驳回', tone: 'o' },
  { value: 'login', label: '登录', tone: 'gray' },
  { value: 'other', label: '其他', tone: 'gray' },
]

const PAGE_SIZE = 20

const filters = reactive({
  target_type: '',
  action: '',
  keyword: '',
  date_from: '',
  date_to: '',
})

const loading = ref(false)
const logs = ref([])
const loadError = ref('')
const page = ref(1)
const total = ref(0)
const expandedId = ref(null)

/** 兼容数组 / items / list / results 等列表包装 */
function extractList(payload) {
  if (Array.isArray(payload)) return payload
  if (!payload || typeof payload !== 'object') return []
  for (const key of ['items', 'list', 'results', 'data', 'records']) {
    if (Array.isArray(payload[key])) return payload[key]
  }
  return []
}

/** 兼容 count / total 两种总数命名 */
function extractTotal(payload, fallback) {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return fallback
  const raw = payload.count ?? payload.total ?? payload.total_count
  const n = Number(raw)
  return Number.isFinite(n) ? n : fallback
}

function pickOperator(raw) {
  // 后端字段为 actor_name；同时兼容其它常见命名
  const value = raw.actor_name ?? raw.operator ?? raw.user ?? raw.actor ?? raw.operator_name ?? raw.username
  if (!value) return '系统'
  if (typeof value === 'string') return value
  return value.name || value.nickname || value.username || value.phone || `#${value.id ?? '—'}`
}

function normalizeLog(raw = {}) {
  const type = raw.target_type || raw.targetType || ''
  return {
    id: raw.id ?? `${raw.created_at}-${Math.random()}`,
    createdAt: raw.created_at || raw.time || raw.timestamp || '',
    operator: pickOperator(raw),
    action: raw.action || 'other',
    actionLabel: raw.action_display || '',
    targetType: type,
    targetId: raw.target_id ?? raw.targetId ?? raw.object_id ?? '',
    summary: raw.summary || raw.description || raw.message || '',
    changes: raw.changes ?? raw.detail ?? null,
  }
}

function actionMeta(action) {
  const hit = ACTIONS.find((a) => a.value === action)
  return hit || { value: action, label: action || '其他', tone: 'gray' }
}

function typeLabel(type) {
  const hit = TARGET_TYPES.find((t) => t.value === type)
  return hit ? hit.label : (type || '—')
}

function formatTime(value) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return String(value)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

/** changes 可能是 JSON 对象，也可能是字符串化 JSON；统一转对象 */
function toObject(value) {
  if (!value) return null
  if (typeof value === 'object') return Array.isArray(value) ? null : value
  if (typeof value === 'string') {
    try {
      const parsed = JSON.parse(value)
      return parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? parsed : null
    } catch (e) {
      return null
    }
  }
  return null
}

/** 标量直接上屏，对象 / 数组压缩成单行 JSON，避免详情里出现 [object Object] */
function formatValue(value) {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'boolean') return value ? '是' : '否'
  if (typeof value === 'object') {
    try {
      return JSON.stringify(value)
    } catch (e) {
      return String(value)
    }
  }
  const text = String(value)
  return text === '' ? '（空）' : text
}

function sameValue(a, b) {
  return JSON.stringify(a ?? null) === JSON.stringify(b ?? null)
}

/**
 * 解析 changes 为可渲染视图，兼容后端两种结构：
 * A) 公告类：{ before: {...}, after: {...} }（仅含变化字段）
 * B) 任务 / 报名 / 订单：平铺 { title, status, task_id }（无 before/after）
 */
function changesView(value) {
  const obj = toObject(value)
  if (!obj) {
    // 可能是纯文本提示，原样展示
    if (typeof value === 'string' && value.trim()) return { mode: 'text', rows: [], text: value }
    return { mode: 'empty', rows: [] }
  }

  const hasBefore = Object.prototype.hasOwnProperty.call(obj, 'before')
  const hasAfter = Object.prototype.hasOwnProperty.call(obj, 'after')

  if (hasBefore || hasAfter) {
    const before = toObject(obj.before) || {}
    const after = toObject(obj.after) || {}
    const fields = [...new Set([...Object.keys(before), ...Object.keys(after)])]
    const rows = []
    fields.forEach((field) => {
      const inBefore = Object.prototype.hasOwnProperty.call(before, field)
      const inAfter = Object.prototype.hasOwnProperty.call(after, field)
      const oldValue = before[field]
      const newValue = after[field]
      // 两侧都有且值相同视为未变化，不占版面
      if (inBefore && inAfter && sameValue(oldValue, newValue)) return
      rows.push({
        field,
        kind: !inBefore ? 'added' : (!inAfter ? 'removed' : 'changed'),
        beforeText: inBefore ? formatValue(oldValue) : '—',
        afterText: inAfter ? formatValue(newValue) : '—',
      })
    })
    // before/after 存在但没有差异时，明确提示，避免误以为渲染失败
    return { mode: rows.length ? 'diff' : 'empty', rows }
  }

  const rows = Object.entries(obj).map(([key, val]) => ({ field: key, valueText: formatValue(val) }))
  return { mode: rows.length ? 'flat' : 'empty', rows }
}

/** 原始 JSON，供「查看原始数据」折叠区使用 */
function rawJson(value) {
  const obj = toObject(value)
  if (obj) {
    try {
      return JSON.stringify(obj, null, 2)
    } catch (e) {
      return String(value)
    }
  }
  if (value === null || value === undefined || value === '') return '—'
  return typeof value === 'string' ? value : String(value)
}

const totalPages = computed(() => (total.value > 0 ? Math.ceil(total.value / PAGE_SIZE) : 1))
const hasPrev = computed(() => page.value > 1)
const hasNext = computed(() => page.value < totalPages.value)

function buildParams() {
  const params = { page: page.value, page_size: PAGE_SIZE }
  if (filters.target_type) params.target_type = filters.target_type
  if (filters.action) params.action = filters.action
  if (filters.keyword.trim()) params.keyword = filters.keyword.trim()
  if (filters.date_from) params.date_from = filters.date_from
  if (filters.date_to) params.date_to = filters.date_to
  return params
}

async function load() {
  loading.value = true
  loadError.value = ''
  expandedId.value = null
  try {
    const payload = await opsApi.getAuditLogs(buildParams())
    const list = extractList(payload)
    logs.value = list.map(normalizeLog)
    total.value = extractTotal(payload, list.length)
    // 兜底：后端不分页时按本地长度推算，避免出现「第 3 页空白」
    if (!Array.isArray(payload) && total.value === 0 && list.length) total.value = list.length
  } catch (e) {
    loadError.value = e?.message || '日志加载失败'
    logs.value = []
    total.value = 0
    toast(loadError.value)
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function reset() {
  filters.target_type = ''
  filters.action = ''
  filters.keyword = ''
  filters.date_from = ''
  filters.date_to = ''
  page.value = 1
  load()
}

function prevPage() {
  if (!hasPrev.value) return
  page.value -= 1
  load()
}

function nextPage() {
  if (!hasNext.value) return
  page.value += 1
  load()
}

function toggleDetail(log) {
  expandedId.value = expandedId.value === log.id ? null : log.id
}

onMounted(load)
</script>

<template>
  <div class="log-page">
    <div class="page-head">
      <div>
        <h1>修改日志</h1>
        <p>平台关键操作留痕，可按对象、动作与时间检索</p>
      </div>
      <button class="btn btn-outline" type="button" :disabled="loading" @click="load">
        <svg class="icon"><use href="#i-clock" /></svg>刷新
      </button>
    </div>

    <section class="card filters">
      <div class="filter-grid">
        <div class="fitem">
          <label>对象类型</label>
          <select v-model="filters.target_type" class="finput">
            <option value="">全部</option>
            <option v-for="t in TARGET_TYPES" :key="t.value" :value="t.value">{{ t.label }}</option>
          </select>
        </div>
        <div class="fitem">
          <label>动作</label>
          <select v-model="filters.action" class="finput">
            <option value="">全部</option>
            <option v-for="a in ACTIONS" :key="a.value" :value="a.value">{{ a.label }}</option>
          </select>
        </div>
        <div class="fitem">
          <label>关键词</label>
          <input v-model="filters.keyword" class="finput" type="search" placeholder="摘要模糊匹配" @keyup.enter="search" />
        </div>
        <div class="fitem">
          <label>开始日期</label>
          <input v-model="filters.date_from" class="finput" type="date" />
        </div>
        <div class="fitem">
          <label>结束日期</label>
          <input v-model="filters.date_to" class="finput" type="date" />
        </div>
        <div class="fbtns">
          <button class="btn btn-primary" type="button" :disabled="loading" @click="search">查询</button>
          <button class="btn btn-outline" type="button" :disabled="loading" @click="reset">重置</button>
        </div>
      </div>
    </section>

    <section class="card pad">
      <h3 class="panel-title">
        日志记录
        <span v-if="!loading">共 {{ total }} 条</span>
      </h3>

      <div v-if="loading" class="state"><span class="spinner"></span>正在加载日志…</div>

      <div v-else-if="loadError" class="state err">
        <span>{{ loadError }}</span>
        <button class="btn btn-outline" type="button" @click="load">重试</button>
      </div>

      <div v-else-if="!logs.length" class="state">
        <svg class="icon empty-ico"><use href="#i-list" /></svg>
        <span>当前条件下没有日志记录</span>
      </div>

      <div v-else class="table-wrap">
        <table>
          <thead>
            <tr><th>时间</th><th>操作人</th><th>动作</th><th>对象</th><th>摘要</th><th class="col-detail">详情</th></tr>
          </thead>
          <tbody>
            <template v-for="log in logs" :key="log.id">
              <tr class="row" @click="toggleDetail(log)">
                <td class="mono">{{ formatTime(log.createdAt) }}</td>
                <td>{{ log.operator }}</td>
                <td><span class="tag" :class="actionMeta(log.action).tone">{{ log.actionLabel || actionMeta(log.action).label }}</span></td>
                <td>
                  <span class="obj-type">{{ typeLabel(log.targetType) }}</span>
                  <span v-if="log.targetId !== '' && log.targetId !== null" class="obj-id">#{{ log.targetId }}</span>
                </td>
                <td class="summary">{{ log.summary || '—' }}</td>
                <td class="col-detail">
                  <span class="link">{{ expandedId === log.id ? '收起' : '展开' }}</span>
                </td>
              </tr>
              <tr v-if="expandedId === log.id" class="detail-row">
                <td colspan="6">
                  <!-- 形态 A：before / after 差异视图 -->
                  <div v-if="changesView(log.changes).mode === 'diff'" class="diff">
                    <div class="diff-head"><span>字段</span><span>变更前</span><span></span><span>变更后</span></div>
                    <div v-for="r in changesView(log.changes).rows" :key="r.field" class="diff-row">
                      <span class="diff-field">{{ r.field }}</span>
                      <span class="diff-val old" :class="{ none: r.kind === 'added' }">{{ r.beforeText }}</span>
                      <span class="diff-arrow">→</span>
                      <span class="diff-val new" :class="{ none: r.kind === 'removed' }">{{ r.afterText }}</span>
                    </div>
                  </div>

                  <!-- 形态 B：平铺 key / value -->
                  <div v-else-if="changesView(log.changes).mode === 'flat'" class="flat">
                    <div v-for="r in changesView(log.changes).rows" :key="r.field" class="flat-row">
                      <span class="flat-key">{{ r.field }}</span>
                      <span class="flat-val">{{ r.valueText }}</span>
                    </div>
                  </div>

                  <!-- 纯文本兜底 -->
                  <p v-else-if="changesView(log.changes).mode === 'text'" class="plain">{{ changesView(log.changes).text }}</p>

                  <p v-else class="empty-detail">该条记录无字段变更详情</p>

                  <details v-if="changesView(log.changes).mode !== 'empty'" class="raw">
                    <summary>查看原始数据</summary>
                    <pre class="json">{{ rawJson(log.changes) }}</pre>
                  </details>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <div v-if="!loading && !loadError && logs.length" class="pager">
        <span class="pager-info">第 {{ page }} / {{ totalPages }} 页</span>
        <div class="pager-btns">
          <button class="btn btn-outline" type="button" :disabled="!hasPrev" @click="prevPage">上一页</button>
          <button class="btn btn-outline" type="button" :disabled="!hasNext" @click="nextPage">下一页</button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.page-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 14px; margin-bottom: 20px; flex-wrap: wrap; }
.page-head h1 { font-size: 22px; font-weight: 800; letter-spacing: -.3px; }
.page-head p { margin: 0; color: var(--ink-3); font-size: 12px; }

.btn { border: 1px solid var(--line); border-radius: 10px; padding: 9px 15px; font-size: 12px; font-weight: 700; background: #fff; color: var(--ink-2); width: auto; flex: none; display: inline-flex; align-items: center; justify-content: center; gap: 6px; }
.btn .icon { width: 15px; height: 15px; }
.btn-primary { background: var(--brand); border-color: var(--brand); color: #fff; }
.btn[disabled] { opacity: .5; cursor: not-allowed; }

.card { padding: 18px; }
.card.filters { margin-bottom: 16px; }
.panel-title { font-size: 15px; font-weight: 700; margin: 0 0 16px; display: flex; align-items: center; justify-content: space-between; }
.panel-title span { font-size: 11px; color: var(--ink-3); font-weight: 500; }

.filter-grid { display: grid; grid-template-columns: repeat(5, minmax(130px, 1fr)) auto; gap: 12px; align-items: end; }
.fitem label { display: block; font-size: 11px; font-weight: 700; color: var(--ink-3); margin-bottom: 6px; }
.finput { width: 100%; height: 36px; border: 1px solid var(--line); border-radius: 9px; padding: 0 10px; font-size: 12px; background: #fff; outline: none; color: var(--ink); }
.finput:focus { border-color: var(--brand); box-shadow: 0 0 0 3px var(--brand-soft); }
.fbtns { display: flex; gap: 8px; }

.state { display: flex; align-items: center; justify-content: center; gap: 10px; padding: 46px 0; color: var(--ink-3); font-size: 12px; flex-wrap: wrap; }
.state.err { color: var(--danger); }
.state .empty-ico { width: 26px; height: 26px; opacity: .5; }
.spinner { width: 14px; height: 14px; border: 2px solid var(--line); border-top-color: var(--brand); border-radius: 50%; animation: spin .7s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th { text-align: left; padding: 12px 14px; background: var(--bg); color: var(--ink-3); font-weight: 600; font-size: 11px; white-space: nowrap; border-bottom: 1px solid var(--line); }
td { padding: 12px 14px; border-bottom: 1px solid var(--line-soft); }
tbody tr:last-child td { border-bottom: none; }
.row { cursor: pointer; }
.row:hover td { background: #FBFAFF; }
.mono { font-family: var(--mono); font-size: 11px; color: var(--ink-2); white-space: nowrap; }
.obj-type { font-weight: 600; }
.obj-id { color: var(--ink-3); margin-left: 4px; font-family: var(--mono); font-size: 11px; }
.summary { max-width: 320px; color: var(--ink-2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.col-detail { text-align: right; white-space: nowrap; }
.link { color: var(--brand); font-weight: 600; cursor: pointer; }
.link:hover { text-decoration: underline; }
.detail-row td { background: #FAFAFD; padding: 0 14px 14px; }
.diff { background: #fff; border: 1px solid var(--line-soft); border-radius: 9px; overflow: hidden; }
.diff-head { display: grid; grid-template-columns: 130px 1fr 26px 1fr; gap: 8px; padding: 8px 12px; background: var(--bg); font-size: 10px; font-weight: 700; color: var(--ink-3); }
.diff-row { display: grid; grid-template-columns: 130px 1fr 26px 1fr; gap: 8px; align-items: start; padding: 8px 12px; border-top: 1px solid var(--line-soft); font-size: 11px; }
.diff-field { font-family: var(--mono); color: var(--ink-2); word-break: break-all; }
.diff-val { padding: 3px 7px; border-radius: 6px; word-break: break-all; line-height: 1.5; }
.diff-val.old { background: var(--danger-soft); color: #B42318; }
.diff-val.new { background: var(--success-soft); color: #057A55; }
.diff-val.none { background: #F2F3F6; color: var(--ink-3); }
.diff-arrow { text-align: center; color: var(--ink-3); font-size: 11px; line-height: 1.9; }
.flat { background: #fff; border: 1px solid var(--line-soft); border-radius: 9px; overflow: hidden; }
.flat-row { display: grid; grid-template-columns: 150px 1fr; gap: 10px; padding: 8px 12px; font-size: 11px; border-top: 1px solid var(--line-soft); }
.flat-row:first-child { border-top: none; }
.flat-key { font-family: var(--mono); color: var(--ink-3); word-break: break-all; }
.flat-val { color: var(--ink); word-break: break-all; }
.plain { margin: 0; font-size: 11px; color: var(--ink-2); }
.empty-detail { margin: 0; font-size: 11px; color: var(--ink-3); }
.raw { margin-top: 8px; }
.raw summary { font-size: 11px; color: var(--brand); cursor: pointer; outline: none; }
.json { margin: 8px 0 0; padding: 12px 14px; background: #fff; border: 1px solid var(--line-soft); border-radius: 9px; font-family: var(--mono); font-size: 11px; line-height: 1.7; color: var(--ink-2); white-space: pre-wrap; word-break: break-all; max-height: 340px; overflow: auto; }

.pager { display: flex; align-items: center; justify-content: space-between; margin-top: 16px; }
.pager-info { font-size: 11px; color: var(--ink-3); }
.pager-btns { display: flex; gap: 8px; }

@media (max-width: 1100px) {
  .filter-grid { grid-template-columns: repeat(2, 1fr); }
  .fbtns { grid-column: 1 / -1; }
}
@media (max-width: 600px) {
  .filter-grid { grid-template-columns: 1fr; }
}
</style>
