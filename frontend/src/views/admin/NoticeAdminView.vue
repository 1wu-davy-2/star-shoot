<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { opsApi } from '@/api/modules/ops'

/**
 * 管理端 · 公告管理
 * 内嵌于 OverviewView 的内容区，通过侧边栏「公告管理」切换，不独占路由。
 */
function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

const LEVELS = [
  { value: 'info', label: '普通', tone: 'b' },
  { value: 'warning', label: '提醒', tone: 'y' },
  { value: 'important', label: '重要', tone: 'r' },
]

const loading = ref(false)
const saving = ref(false)
const list = ref([])
const loadError = ref('')
const keyword = ref('')

const modalOpen = ref(false)
const deleteTarget = ref(null)
const formError = ref('')

const form = reactive({
  id: null,
  title: '',
  content: '',
  level: 'info',
  is_pinned: false,
})

/** 兼容后端可能返回的多种列表包装：数组 / items / list / results / data */
function extractList(payload) {
  if (Array.isArray(payload)) return payload
  if (!payload || typeof payload !== 'object') return []
  for (const key of ['items', 'list', 'results', 'data', 'records']) {
    if (Array.isArray(payload[key])) return payload[key]
  }
  return []
}

function normalizeNotice(raw = {}) {
  const level = ['info', 'warning', 'important'].includes(raw.level) ? raw.level : 'info'
  let active = true
  if (typeof raw.is_active === 'boolean') active = raw.is_active
  else if (typeof raw.active === 'boolean') active = raw.active
  else if (typeof raw.enabled === 'boolean') active = raw.enabled
  else if (typeof raw.status === 'string') active = !['inactive', 'disabled', 'off', '0'].includes(raw.status)
  return {
    id: raw.id,
    title: raw.title || '(无标题)',
    content: raw.content || '',
    level,
    pinned: Boolean(raw.is_pinned ?? raw.pinned ?? raw.is_top ?? false),
    active,
    publishedAt: raw.published_at || raw.publish_time || raw.created_at || '',
    raw,
  }
}

function levelMeta(level) {
  return LEVELS.find((l) => l.value === level) || LEVELS[0]
}

function formatTime(value) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return String(value)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

const visibleList = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  if (!kw) return list.value
  return list.value.filter((n) => `${n.title} ${n.content}`.toLowerCase().includes(kw))
})

async function load() {
  loading.value = true
  loadError.value = ''
  try {
    let payload
    try {
      // all=1：管理员显式声明「含停用」的全量（优先级高于 is_active）；page_size 取上限避免被截断
      payload = await opsApi.getNotices({ all: 1, page_size: 100 })
    } catch (e) {
      // 兜底：后端旧版本不支持 all / page_size 时退回默认查询
      payload = await opsApi.getNotices({})
    }
    list.value = extractList(payload).map(normalizeNotice)
  } catch (e) {
    loadError.value = e?.message || '公告加载失败'
    list.value = []
    toast(loadError.value)
  } finally {
    loading.value = false
  }
}

function openCreate() {
  formError.value = ''
  form.id = null
  form.title = ''
  form.content = ''
  form.level = 'info'
  form.is_pinned = false
  modalOpen.value = true
}

function openEdit(item) {
  formError.value = ''
  form.id = item.id
  form.title = item.title === '(无标题)' ? '' : item.title
  form.content = item.content
  form.level = item.level
  form.is_pinned = item.pinned
  modalOpen.value = true
}

function closeModal() {
  if (saving.value) return
  modalOpen.value = false
}

async function save() {
  if (saving.value) return
  if (!form.title.trim()) {
    formError.value = '请填写公告标题'
    return
  }
  if (!form.content.trim()) {
    formError.value = '请填写公告正文'
    return
  }
  saving.value = true
  formError.value = ''
  const payload = {
    title: form.title.trim(),
    content: form.content.trim(),
    level: form.level,
    is_pinned: form.is_pinned,
  }
  try {
    if (form.id) {
      await opsApi.updateNotice(form.id, payload)
      toast('公告已更新')
    } else {
      await opsApi.createNotice(payload)
      toast('公告已发布')
    }
    modalOpen.value = false
    await load()
  } catch (e) {
    formError.value = e?.message || '保存失败，请稍后重试'
    toast(formError.value)
  } finally {
    saving.value = false
  }
}

async function toggleActive(item) {
  try {
    // 后端 PUT/PATCH 为 partial 语义，只传 is_active，避免覆盖 published_at 等字段
    await opsApi.updateNotice(item.id, { is_active: !item.active })
    toast(item.active ? '公告已停用' : '公告已启用')
    await load()
  } catch (e) {
    toast(e?.message || '操作失败，请稍后重试')
  }
}

function askDelete(item) {
  deleteTarget.value = item
}

async function confirmDelete() {
  const item = deleteTarget.value
  if (!item) return
  try {
    // 后端为软删除（置 is_active=false 并留痕），这里同步从当前列表移除，避免列表里出现"停用"残影
    await opsApi.deleteNotice(item.id)
    list.value = list.value.filter((n) => n.id !== item.id)
    toast('公告已删除')
    deleteTarget.value = null
  } catch (e) {
    toast(e?.message || '删除失败，请稍后重试')
  }
}

onMounted(load)
</script>

<template>
  <div class="notice-page">
    <div class="page-head">
      <div>
        <h1>公告管理</h1>
        <p>面向达人端 / 商家端发布的平台公告</p>
      </div>
      <div class="head-actions">
        <div class="search">
          <svg class="icon"><use href="#i-search" /></svg>
          <input v-model="keyword" type="search" placeholder="搜索标题或正文" />
        </div>
        <button class="btn btn-primary" type="button" @click="openCreate">
          <svg class="icon"><use href="#i-plus" /></svg>发布公告
        </button>
      </div>
    </div>

    <section class="card pad">
      <h3 class="panel-title">
        公告列表
        <span v-if="!loading">共 {{ visibleList.length }} 条 · 含已停用（删除为下架，仍保留历史）</span>
      </h3>

      <div v-if="loading" class="state">
        <span class="spinner"></span>正在加载公告…
      </div>

      <div v-else-if="loadError" class="state err">
        <span>{{ loadError }}</span>
        <button class="btn btn-outline" type="button" @click="load">重试</button>
      </div>

      <div v-else-if="!visibleList.length" class="state">
        <svg class="icon empty-ico"><use href="#i-bell" /></svg>
        <span>{{ keyword ? '没有匹配的公告' : '暂无公告，点击右上角发布第一条' }}</span>
      </div>

      <div v-else class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>标题</th><th>级别</th><th>置顶</th><th>状态</th><th>发布时间</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="n in visibleList" :key="n.id">
              <td class="title-cell">
                <b>{{ n.title }}</b>
                <span class="excerpt">{{ n.content }}</span>
              </td>
              <td><span class="tag" :class="levelMeta(n.level).tone">{{ levelMeta(n.level).label }}</span></td>
              <td>
                <span v-if="n.pinned" class="tag o">置顶</span>
                <span v-else class="muted">—</span>
              </td>
              <td>
                <span class="tag" :class="n.active ? 'g' : 'gray'">{{ n.active ? '生效' : '停用' }}</span>
              </td>
              <td class="muted">{{ formatTime(n.publishedAt) }}</td>
              <td class="ops">
                <span class="link" @click="openEdit(n)">编辑</span>
                <span class="link" @click="toggleActive(n)">{{ n.active ? '停用' : '启用' }}</span>
                <span class="link danger" @click="askDelete(n)">删除</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- 发布 / 编辑弹窗 -->
    <Teleport to="body">
      <div v-if="modalOpen" class="mask" @click.self="closeModal">
        <div class="dialog" role="dialog" aria-modal="true">
          <header class="dialog-head">
            <h4>{{ form.id ? '编辑公告' : '发布公告' }}</h4>
            <button class="dialog-x" type="button" @click="closeModal" aria-label="关闭">×</button>
          </header>

          <div class="dialog-body">
            <div class="field">
              <label>标题 <i class="req-star">*</i></label>
              <input v-model="form.title" class="text-input" maxlength="100" placeholder="如：双十二寄拍活动公告" />
            </div>

            <div class="field">
              <label>正文 <i class="req-star">*</i></label>
              <textarea v-model="form.content" class="text-area" rows="6" maxlength="2000" placeholder="填写公告详细内容…"></textarea>
            </div>

            <div class="field-row">
              <div class="field">
                <label>级别</label>
                <select v-model="form.level" class="text-input">
                  <option v-for="l in LEVELS" :key="l.value" :value="l.value">{{ l.label }}</option>
                </select>
              </div>
              <label class="check">
                <input v-model="form.is_pinned" type="checkbox" />
                <span>置顶展示</span>
              </label>
            </div>

            <p v-if="formError" class="form-err">{{ formError }}</p>
          </div>

          <footer class="dialog-foot">
            <button class="btn btn-outline" type="button" :disabled="saving" @click="closeModal">取消</button>
            <button class="btn btn-primary" type="button" :disabled="saving" @click="save">
              {{ saving ? '保存中…' : (form.id ? '保存修改' : '发布') }}
            </button>
          </footer>
        </div>
      </div>
    </Teleport>

    <!-- 删除二次确认 -->
    <Teleport to="body">
      <div v-if="deleteTarget" class="mask" @click.self="deleteTarget = null">
        <div class="dialog dialog-sm" role="dialog" aria-modal="true">
          <header class="dialog-head"><h4>删除公告</h4></header>
          <div class="dialog-body">
            <p class="confirm-text">确定删除「{{ deleteTarget.title }}」？删除后前台不再展示，操作会记入修改日志。</p>
          </div>
          <footer class="dialog-foot">
            <button class="btn btn-outline" type="button" @click="deleteTarget = null">取消</button>
            <button class="btn btn-danger" type="button" @click="confirmDelete">确认删除</button>
          </footer>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.page-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 14px; margin-bottom: 20px; flex-wrap: wrap; }
.page-head h1 { font-size: 22px; font-weight: 800; letter-spacing: -.3px; }
.page-head p { margin: 0; color: var(--ink-3); font-size: 12px; }
.head-actions { display: flex; align-items: center; gap: 10px; }
.search { display: flex; align-items: center; gap: 7px; height: 36px; padding: 0 11px; background: #fff; border: 1px solid var(--line); border-radius: 10px; color: var(--ink-3); }
.search .icon { width: 15px; height: 15px; }
.search input { border: none; outline: none; background: transparent; font-size: 12px; width: 180px; color: var(--ink); }
.search input::placeholder { color: #B4BAC7; }

.card { padding: 18px; }
.panel-title { font-size: 15px; font-weight: 700; margin: 0 0 16px; display: flex; align-items: center; justify-content: space-between; }
.panel-title span { font-size: 11px; color: var(--ink-3); font-weight: 500; }

.btn { border: 1px solid var(--line); border-radius: 10px; padding: 9px 15px; font-size: 12px; font-weight: 700; background: #fff; color: var(--ink-2); width: auto; flex: none; display: inline-flex; align-items: center; gap: 6px; }
.btn .icon { width: 15px; height: 15px; }
.btn-primary { background: var(--brand); border-color: var(--brand); color: #fff; }
.btn-danger { background: var(--danger); border-color: var(--danger); color: #fff; }
.btn[disabled] { opacity: .55; cursor: not-allowed; }

.state { display: flex; align-items: center; justify-content: center; gap: 10px; padding: 46px 0; color: var(--ink-3); font-size: 12px; flex-wrap: wrap; }
.state.err { color: var(--danger); }
.state .empty-ico { width: 26px; height: 26px; opacity: .5; }
.spinner { width: 14px; height: 14px; border: 2px solid var(--line); border-top-color: var(--brand); border-radius: 50%; animation: spin .7s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th { text-align: left; padding: 12px 14px; background: var(--bg); color: var(--ink-3); font-weight: 600; font-size: 11px; white-space: nowrap; border-bottom: 1px solid var(--line); }
td { padding: 13px 14px; border-bottom: 1px solid var(--line-soft); vertical-align: top; }
tbody tr:last-child td { border-bottom: none; }
.title-cell b { display: block; font-size: 13px; }
.title-cell .excerpt { display: block; margin-top: 3px; font-size: 11px; color: var(--ink-3); max-width: 360px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.muted { color: var(--ink-3); }
.ops { display: flex; gap: 12px; white-space: nowrap; }
.link { color: var(--brand); font-weight: 600; cursor: pointer; }
.link.danger { color: var(--danger); }
.link:hover { text-decoration: underline; }

.mask { position: fixed; inset: 0; background: rgba(20, 22, 33, .45); display: flex; align-items: center; justify-content: center; z-index: 70; padding: 20px; }
.dialog { width: 100%; max-width: 540px; background: #fff; border-radius: 14px; box-shadow: 0 20px 60px rgba(20, 22, 33, .22); overflow: hidden; }
.dialog-sm { max-width: 400px; }
.dialog-head { display: flex; align-items: center; justify-content: space-between; padding: 16px 20px; border-bottom: 1px solid var(--line-soft); }
.dialog-head h4 { font-size: 15px; font-weight: 800; }
.dialog-x { border: none; background: transparent; font-size: 20px; line-height: 1; color: var(--ink-3); }
.dialog-body { padding: 18px 20px; max-height: 62vh; overflow-y: auto; }
.dialog-foot { display: flex; justify-content: flex-end; gap: 10px; padding: 14px 20px; border-top: 1px solid var(--line-soft); background: var(--bg); }
.field { margin-bottom: 14px; }
.field label { display: block; font-size: 12px; font-weight: 700; margin-bottom: 7px; }
.req-star { color: var(--danger); font-style: normal; }
.text-input, .text-area { width: 100%; border: 1px solid var(--line); border-radius: 9px; padding: 9px 11px; font-size: 13px; background: #fff; outline: none; }
.text-input { height: 40px; }
.text-area { resize: vertical; line-height: 1.7; }
.text-input:focus, .text-area:focus { border-color: var(--brand); box-shadow: 0 0 0 3px var(--brand-soft); }
.field-row { display: flex; align-items: center; gap: 18px; }
.field-row .field { flex: 1; margin-bottom: 0; }
.check { display: flex; align-items: center; gap: 7px; font-size: 12px; color: var(--ink-2); padding-top: 18px; cursor: pointer; }
.check input { accent-color: var(--brand); width: 15px; height: 15px; }
.form-err { margin: 14px 0 0; font-size: 12px; color: var(--danger); }
.confirm-text { font-size: 13px; color: var(--ink-2); line-height: 1.7; margin: 0; }

@media (max-width: 900px) {
  .head-actions { width: 100%; }
  .search { flex: 1; }
  .search input { width: 100%; }
}
</style>
