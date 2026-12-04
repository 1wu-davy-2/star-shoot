<script setup>
import { computed, onMounted, ref } from 'vue'
import { http } from '@/api/client'

/**
 * 管理端 · 资金管理（提现审核）
 * 列表：GET /wallet/admin/withdrawals?status=
 * 审核：POST /wallet/withdrawals/{id}/approve | /reject
 * 内嵌于 OverviewView 内容区，通过侧栏「资金管理」切换，不独占路由。
 */

const rows = ref([])
const summary = ref({ pending_count: 0, pending_amount: '0.00' })
const loading = ref(false)
const errorText = ref('')
const statusFilter = ref('pending')
const keyword = ref('')

const dialog = ref(null) // { row, approved }
const note = ref('')
const submitting = ref(false)

const TABS = [
  { value: 'pending', label: '待处理' },
  { value: 'paid', label: '已到账' },
  { value: 'rejected', label: '已驳回' },
  { value: '', label: '全部' },
]

const STATUS_TONE = {
  pending: 'orange',
  paid: 'green',
  approved: 'green',
  rejected: 'red',
}

const filtered = computed(() => {
  const k = keyword.value.trim()
  if (!k) return rows.value
  return rows.value.filter((r) => (
    (r.user_name || '').includes(k) ||
    (r.alipay_real_name || '').includes(k) ||
    (r.alipay_account || '').includes(k) ||
    (r.user_phone || '').includes(k) ||
    String(r.id) === k
  ))
})

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

async function fetchRows() {
  loading.value = true
  errorText.value = ''
  try {
    const params = {}
    if (statusFilter.value) params.status = statusFilter.value
    const data = await http.get('/wallet/admin/withdrawals', params)
    rows.value = data?.items || []
    if (data?.summary) summary.value = data.summary
  } catch (e) {
    errorText.value = e?.message || '提现列表加载失败'
    rows.value = []
  } finally {
    loading.value = false
  }
}

function setStatus(v) {
  statusFilter.value = v
  fetchRows()
}

function openReview(row, approved) {
  dialog.value = { row, approved }
  note.value = ''
}

function closeDialog() {
  if (submitting.value) return
  dialog.value = null
}

async function confirmReview() {
  if (!dialog.value || submitting.value) return
  submitting.value = true
  const { row, approved } = dialog.value
  try {
    const action = approved ? 'approve' : 'reject'
    await http.post(`/wallet/withdrawals/${row.id}/${action}`, { note: note.value })
    toast(approved ? '已通过，标记为已到账' : '已驳回，金额退回达人余额')
    dialog.value = null
    await fetchRows()
  } catch (e) {
    toast(e?.message || '操作失败，请稍后重试')
  } finally {
    submitting.value = false
  }
}

function money(v) {
  const n = Number(v || 0)
  return n.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function maskAccount(v) {
  if (!v) return '—'
  const s = String(v)
  if (s.includes('@')) {
    const [name, domain] = s.split('@')
    return `${name.slice(0, 2)}***@${domain}`
  }
  return s.length > 4 ? `${s.slice(0, 3)}****${s.slice(-4)}` : s
}

onMounted(fetchRows)
</script>

<template>
  <div class="withdrawal-admin">
    <div class="page-head">
      <div>
        <h1>资金管理</h1>
        <p>达人提现申请审核 · 通过后标记已到账，驳回则金额退回达人余额</p>
      </div>
      <div class="summary">
        <div class="sm-item">
          <span>待处理</span>
          <b>{{ summary.pending_count }} 笔</b>
        </div>
        <div class="sm-item">
          <span>待处理金额</span>
          <b class="money">¥{{ money(summary.pending_amount) }}</b>
        </div>
      </div>
    </div>

    <div class="filterbar">
      <div class="tabs">
        <button
          v-for="t in TABS" :key="t.value" type="button" class="tab"
          :class="{ active: statusFilter === t.value }" @click="setStatus(t.value)"
        >{{ t.label }}</button>
      </div>
      <div class="spacer" />
      <div class="search">
        <svg class="icon"><use href="#i-search" /></svg>
        <input v-model="keyword" type="text" placeholder="搜索达人 / 支付宝账号" />
      </div>
    </div>

    <section class="card">
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>申请单号</th><th>达人</th><th>提现金额</th>
              <th>支付宝实名</th><th>支付宝账号</th><th>申请时间</th><th>状态</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="8" class="empty">加载中…</td>
            </tr>
            <tr v-else-if="errorText">
              <td colspan="8" class="empty">
                {{ errorText }}
                <button type="button" class="link ok" @click="fetchRows">重试</button>
              </td>
            </tr>
            <tr v-else-if="!filtered.length">
              <td colspan="8" class="empty">暂无提现申请</td>
            </tr>
            <tr v-for="r in filtered" :key="r.id">
              <td><b>#{{ r.id }}</b></td>
              <td>
                <div class="cell-main">
                  <b>{{ r.user_name || '—' }}</b>
                  <span>{{ r.user_phone || '' }}</span>
                </div>
              </td>
              <td><b class="money">¥{{ money(r.amount) }}</b></td>
              <td>{{ r.alipay_real_name || '—' }}</td>
              <td>{{ maskAccount(r.alipay_account) }}</td>
              <td>{{ r.created_at }}</td>
              <td>
                <span class="tag" :class="STATUS_TONE[r.status] || 'gray'">
                  {{ r.status_display || r.status }}
                </span>
              </td>
              <td>
                <div v-if="r.status === 'pending'" class="op">
                  <button type="button" class="link ok" @click="openReview(r, true)">通过</button>
                  <button type="button" class="link no" @click="openReview(r, false)">驳回</button>
                </div>
                <span v-else class="muted">{{ r.handled_at || '已处理' }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <div v-if="dialog" class="mask" @click.self="closeDialog">
      <div class="dialog">
        <h3>{{ dialog.approved ? '确认通过该提现申请？' : '确认驳回该提现申请？' }}</h3>
        <div class="dlg-info">
          <div><span>达人</span><b>{{ dialog.row.user_name }}</b></div>
          <div><span>金额</span><b class="money">¥{{ money(dialog.row.amount) }}</b></div>
          <div><span>支付宝</span><b>{{ dialog.row.alipay_real_name }} · {{ maskAccount(dialog.row.alipay_account) }}</b></div>
        </div>
        <p class="dlg-tip">
          {{ dialog.approved
            ? '通过后系统会把该笔金额标记为已到账，并补记一条提现流水。'
            : '驳回后金额将退回达人可提现余额，达人可重新申请。' }}
        </p>
        <label class="dlg-label">备注（选填）</label>
        <textarea v-model="note" rows="2" placeholder="填写处理说明，会展示给达人" />
        <div class="dlg-actions">
          <button type="button" class="btn-ghost" @click="closeDialog">取消</button>
          <button
            type="button" class="btn-solid" :class="{ danger: !dialog.approved }"
            :disabled="submitting" @click="confirmReview"
          >{{ submitting ? '处理中…' : (dialog.approved ? '确认通过' : '确认驳回') }}</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.withdrawal-admin { width: 100%; }
.page-head { display: flex; align-items: flex-end; justify-content: space-between; margin-bottom: 18px; gap: 16px; }
.page-head h1 { font-size: 22px; font-weight: 800; margin: 0 0 4px; }
.page-head p { margin: 0; font-size: 12px; color: var(--ink-3); }
.summary { display: flex; gap: 10px; }
.sm-item { background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 9px 14px; text-align: right; }
.sm-item span { display: block; font-size: 10px; color: var(--ink-3); }
.sm-item b { font-size: 15px; font-weight: 800; }
.money { color: var(--accent); }

.filterbar { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; flex-wrap: wrap; }
.tabs { display: flex; gap: 4px; background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 4px; }
.tab { border: none; background: transparent; padding: 7px 13px; border-radius: 7px; font-size: 12px; font-weight: 600; color: var(--ink-2); cursor: pointer; white-space: nowrap; }
.tab.active { background: var(--brand); color: #fff; }
.spacer { flex: 1; }
.search { display: flex; align-items: center; gap: 7px; background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 0 12px; height: 36px; width: 240px; }
.search input { border: none; outline: none; font-size: 12px; width: 100%; background: transparent; }
.search .icon { width: 15px; height: 15px; color: var(--ink-3); }

.card { background: #fff; border: 1px solid var(--line); border-radius: var(--r); box-shadow: var(--sh); }
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th { text-align: left; padding: 12px 14px; background: #FAFAFC; color: var(--ink-3); font-size: 11px; font-weight: 600; white-space: nowrap; border-bottom: 1px solid var(--line); }
td { padding: 12px 14px; border-bottom: 1px solid #F3F4F8; white-space: nowrap; }
tbody tr:last-child td { border-bottom: none; }
tbody tr:hover { background: #FBFAFF; }
.empty { text-align: center; color: var(--ink-3); padding: 26px 0; }
.cell-main b { display: block; font-size: 12px; }
.cell-main span { font-size: 10px; color: var(--ink-3); }
.tag { display: inline-block; font-size: 10px; padding: 3px 8px; border-radius: 5px; font-weight: 700; }
.tag.orange { background: #FFF3E6; color: #D97706; }
.tag.green { background: #E8F7EE; color: #15803D; }
.tag.red { background: #FDECEC; color: #DC2626; }
.tag.gray { background: #F2F3F6; color: var(--ink-3); }
.op { display: flex; gap: 10px; }
.link { border: none; background: none; font-size: 12px; font-weight: 700; cursor: pointer; padding: 0; }
.link.ok { color: var(--brand); }
.link.no { color: #DC2626; }
.muted { color: var(--ink-3); font-size: 11px; }

.mask { position: fixed; inset: 0; background: rgba(17,19,28,.45); display: flex; align-items: center; justify-content: center; z-index: 50; }
.dialog { width: 420px; background: #fff; border-radius: 14px; padding: 22px; box-shadow: 0 20px 60px rgba(0,0,0,.2); }
.dialog h3 { margin: 0 0 14px; font-size: 16px; font-weight: 800; }
.dlg-info { background: #FAFAFC; border-radius: 10px; padding: 12px 14px; display: flex; flex-direction: column; gap: 8px; margin-bottom: 12px; }
.dlg-info div { display: flex; justify-content: space-between; gap: 12px; font-size: 12px; }
.dlg-info span { color: var(--ink-3); }
.dlg-info b { font-weight: 700; }
.dlg-tip { font-size: 11px; color: var(--ink-3); line-height: 1.7; margin: 0 0 12px; }
.dlg-label { font-size: 11px; font-weight: 700; color: var(--ink-2); display: block; margin-bottom: 6px; }
.dialog textarea { width: 100%; border: 1px solid var(--line); border-radius: 9px; padding: 9px 11px; font-size: 12px; font-family: inherit; outline: none; resize: vertical; box-sizing: border-box; }
.dlg-actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 16px; }
.btn-ghost { border: 1px solid var(--line); background: #fff; border-radius: 9px; padding: 9px 18px; font-size: 12px; font-weight: 700; cursor: pointer; color: var(--ink-2); }
.btn-solid { border: none; background: var(--brand); color: #fff; border-radius: 9px; padding: 9px 18px; font-size: 12px; font-weight: 700; cursor: pointer; }
.btn-solid.danger { background: #DC2626; }
.btn-solid:disabled { opacity: .5; cursor: not-allowed; }
</style>
