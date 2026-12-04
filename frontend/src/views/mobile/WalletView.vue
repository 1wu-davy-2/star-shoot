<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import TabBar from '@/components/TabBar.vue'
import { walletApi } from '@/api/modules/wallet'
import { userApi } from '@/api/modules/user'
import { WITHDRAW_STATUS_LABELS } from '@/constants/enums'

/**
 * 我的钱包
 * - 余额/累计收益/待入账：GET /wallet
 * - 收支明细：GET /wallet/transactions，并合并提现单（显示 提现中 / 已到账 / 已驳回）
 * - 提现：先查支付宝实名（GET /me/alipay），未认证引导去认证；
 *   已认证则输入金额（最低 50、且为 50 的整数倍）→ POST /wallet/withdrawals
 */

const router = useRouter()

const MIN_AMOUNT = 50
const STEP = 50
const ARRIVAL_WORKDAYS = 3

const loading = ref(true)
const wallet = ref({ balance: '0.00', total_income: '0.00', frozen: '0.00' })
const stats = ref({})
const bills = ref([])
const errorText = ref('')

// 提现弹窗
const sheetOpen = ref(false)
const sheetMode = ref('amount') // amount | guide（未实名引导）
const alipay = ref({ status: 'unbound', real_name: '', alipay_account: '' })
const amount = ref('')
const submitting = ref(false)
const sheetLoading = ref(false)

const balanceNum = computed(() => Number(wallet.value.balance || 0))
const amountNum = computed(() => Number(amount.value || 0))
const maxWithdrawable = computed(() => {
  // 只能提 50 的整数倍，且不超过余额
  const byBalance = Math.floor(balanceNum.value / STEP) * STEP
  return Math.max(byBalance, 0)
})
/** 余额不足最低提现额（50）时，整个提现入口不可用 */
const belowMin = computed(() => balanceNum.value < MIN_AMOUNT)
const amountValid = computed(() => (
  amountNum.value >= MIN_AMOUNT &&
  amountNum.value % STEP === 0 &&
  amountNum.value <= balanceNum.value
))
const canSubmit = computed(() => amountValid.value && !submitting.value)
const amountTip = computed(() => {
  if (belowMin.value) return `可提现余额 ¥${money(balanceNum.value)}，不足最低提现额 ¥${MIN_AMOUNT}`
  if (amount.value === '') return `最低 ${MIN_AMOUNT} 元，且须为 ${STEP} 的整数倍`
  if (amountNum.value < MIN_AMOUNT) return `最低提现金额为 ${MIN_AMOUNT} 元`
  if (amountNum.value % STEP !== 0) return `提现金额必须为 ${STEP} 的整数倍`
  if (amountNum.value > balanceNum.value) return '提现金额不能超过可提现余额'
  return `预计 ${ARRIVAL_WORKDAYS} 个工作日内到账`
})
const hasPendingWithdrawal = computed(() => (
  bills.value.some((b) => b.kind === 'withdrawal' && b.status === 'pending')
))

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

function money(v) {
  const n = Number(v || 0)
  return n.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

/** 把「流水 + 提现单」合并成统一的明细条目，按时间倒序。

提现单是主线索：
- pending / rejected：只有提现单，直接展示（提现中 / 已驳回）；
- paid：审核通过时后端会补记一条 withdraw 流水（描述含「申请 {id}」），
  此时以提现单为准，跳过那条流水，避免同一笔钱显示两次。
*/
function buildBills(txns, withdrawals) {
  const list = []
  const wdList = Array.isArray(withdrawals) ? withdrawals : []

  // 已打款提现单对应的流水 ID，用于去重
  const paidWdIds = new Set(
    wdList.filter((w) => w.status === 'paid').map((w) => String(w.id))
  )

  for (const t of txns || []) {
    if (t.type === 'withdraw') {
      const m = /申请\s*(\d+)/.exec(t.description || '')
      if (m && paidWdIds.has(m[1])) continue // 已有同笔提现单，跳过
    }
    list.push({
      key: `t-${t.id}`,
      kind: 'txn',
      title: t.type === 'withdraw' ? '提现打款' : (t.description || '资金变动'),
      sub: t.type_display || '',
      time: t.created_at || '',
      amount: Number(t.amount || 0),
      direction: t.type === 'withdraw' ? 'out' : 'in',
      status: '',
    })
  }

  for (const w of wdList) {
    list.push({
      key: `w-${w.id}`,
      kind: 'withdrawal',
      title: '提现到支付宝',
      sub: WITHDRAW_STATUS_LABELS[w.status] || w.status_display || '处理中',
      time: w.created_at || '',
      amount: Number(w.amount || 0),
      direction: 'out',
      status: w.status,
    })
  }

  // 时间格式统一为 YYYY-MM-DD HH:mm:ss，直接按字符串倒序
  return list.sort((a, b) => String(b.time).localeCompare(String(a.time)))
}

async function loadAll() {
  loading.value = true
  errorText.value = ''
  try {
    const [w, txnPage, withdrawals] = await Promise.all([
      walletApi.getWallet(),
      walletApi.getBills({ page_size: 50 }),
      walletApi.getWithdrawals().catch(() => []),
    ])
    wallet.value = {
      balance: w?.balance ?? '0.00',
      total_income: w?.total_income ?? '0.00',
      frozen: w?.frozen ?? '0.00',
    }
    stats.value = w?.statistics || {}
    const txns = Array.isArray(txnPage)
      ? txnPage
      : (txnPage?.items || txnPage?.results || [])
    bills.value = buildBills(txns, Array.isArray(withdrawals) ? withdrawals : [])
  } catch (e) {
    errorText.value = e?.message || '钱包数据加载失败'
  } finally {
    loading.value = false
  }
}

/** 点击「提现到支付宝」：先判断支付宝实名状态 */
async function openWithdraw() {
  sheetOpen.value = true
  sheetLoading.value = true
  amount.value = ''
  try {
    const data = await userApi.getAlipay()
    alipay.value = data || { status: 'unbound' }
    // 只有 verified 才能直接填金额，其余状态引导去认证
    sheetMode.value = data?.status === 'verified' ? 'amount' : 'guide'
  } catch (e) {
    // 接口异常时保守引导，不阻塞用户
    alipay.value = { status: 'unbound' }
    sheetMode.value = 'guide'
  } finally {
    sheetLoading.value = false
  }
}

function closeSheet() {
  if (submitting.value) return
  sheetOpen.value = false
}

function goVerify() {
  sheetOpen.value = false
  router.push('/m/verify')
}

function fillAll() {
  if (belowMin.value) {
    // 余额不足 50，明确告诉用户原因，而不是点了没反应
    toast(`可提现余额 ¥${money(balanceNum.value)}，不足最低提现额 ¥${MIN_AMOUNT}`)
    return
  }
  amount.value = String(maxWithdrawable.value)
}

/** 输入框只允许非负数字（避免出现 -1 这类非法金额） */
function onAmountInput(e) {
  let v = String(e.target.value || '')
  v = v.replace(/[^\d.]/g, '')
  // 只保留第一个小数点，且最多两位小数
  const parts = v.split('.')
  if (parts.length > 2) v = `${parts[0]}.${parts.slice(1).join('')}`
  if (v.includes('.')) {
    const [int, dec] = v.split('.')
    v = `${int}.${(dec || '').slice(0, 2)}`
  }
  amount.value = v
  e.target.value = v
}

async function submitWithdraw() {
  if (!amountValid.value || submitting.value) return
  submitting.value = true
  try {
    await walletApi.withdraw({ amount: amountNum.value.toFixed(2) })
    sheetOpen.value = false
    toast(`提现申请已提交，预计 ${ARRIVAL_WORKDAYS} 个工作日内到账`)
    await loadAll()
  } catch (e) {
    toast(e?.message || '提现失败，请稍后重试')
  } finally {
    submitting.value = false
  }
}

onMounted(loadAll)
</script>

<template>
  <div class="page">
    <div class="nav">
      <button class="nav-back" type="button" @click="router.push('/m/me')"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">我的钱包</div>
      <button class="nav-act" type="button" @click="router.push('/m/verify')"><svg class="icon"><use href="#i-wallet" /></svg></button>
    </div>

    <div class="wallet-card">
      <label>可提现余额（元）</label>
      <b>{{ money(wallet.balance) }}</b>
      <button class="btn btn-p" type="button" @click="openWithdraw">提现到支付宝</button>
      <p v-if="belowMin && !loading" class="pending-tip">余额不足 ¥{{ MIN_AMOUNT }}，暂不可提现</p>
      <p v-else-if="hasPendingWithdrawal" class="pending-tip">有提现正在处理中，预计 {{ ARRIVAL_WORKDAYS }} 个工作日内到账</p>
    </div>

    <div class="wallet-stats">
      <div class="wallet-stat"><b class="brand">¥{{ money(stats.total_income ?? wallet.total_income) }}</b><span>累计收益</span></div>
      <div class="wallet-stat"><b class="accent">¥{{ money(stats.pending_withdraw_amount) }}</b><span>提现中</span></div>
      <div class="wallet-stat"><b>¥{{ money(wallet.frozen) }}</b><span>冻结金额</span></div>
    </div>

    <div class="sec">收支明细</div>

    <div v-if="loading" class="state">加载中…</div>
    <div v-else-if="errorText" class="state">
      {{ errorText }}
      <button class="retry" type="button" @click="loadAll">重试</button>
    </div>
    <div v-else-if="!bills.length" class="state">还没有资金记录</div>

    <div v-else class="bills">
      <div v-for="bill in bills" :key="bill.key" class="bill">
        <div class="bi" :class="{ out: bill.direction === 'out' }">
          <svg class="icon"><use :href="bill.direction === 'out' ? '#i-wallet' : '#i-coin'" /></svg>
        </div>
        <div class="bill-info">
          <b>
            {{ bill.title }}
            <i v-if="bill.kind === 'withdrawal'" class="wd-tag" :class="`wd-${bill.status}`">{{ bill.sub }}</i>
          </b>
          <span>{{ bill.kind === 'withdrawal' ? '提现' : bill.sub }} · {{ bill.time }}</span>
        </div>
        <div class="bill-amt" :class="{ plus: bill.direction === 'in' }">
          {{ bill.direction === 'in' ? '+' : '-' }}¥{{ money(bill.amount) }}
        </div>
      </div>
    </div>

    <!-- 提现弹层 -->
    <div v-if="sheetOpen" class="mask" @click.self="closeSheet">
      <div class="sheet">
        <div class="sheet-head">
          <b>提现到支付宝</b>
          <button class="sheet-close" type="button" @click="closeSheet">✕</button>
        </div>

        <div v-if="sheetLoading" class="sheet-state">加载中…</div>

        <!-- 情况 1：未填写/未通过支付宝实名 → 引导去填写 -->
        <template v-else-if="sheetMode === 'guide'">
          <div class="guide">
            <div class="guide-icon"><svg class="icon"><use href="#i-wallet" /></svg></div>
            <h3>{{ alipay.status === 'pending' ? '实名认证审核中' : (alipay.status === 'rejected' ? '实名认证未通过' : '还没有填写支付宝信息') }}</h3>
            <p v-if="alipay.status === 'pending'">
              你提交的支付宝实名信息正在审核，通过后即可提现。
            </p>
            <p v-else-if="alipay.status === 'rejected'">
              上次提交的信息未通过审核，请重新填写正确的支付宝实名信息。
            </p>
            <p v-else>
              提现需要先完成支付宝实名认证，填写真实姓名与支付宝账号。
            </p>
          </div>
          <button class="btn btn-p sheet-btn" type="button" @click="goVerify">
            {{ alipay.status === 'pending' ? '查看认证进度' : '去填写支付宝信息' }}
          </button>
        </template>

        <!-- 情况 2：已实名 → 输入金额 -->
        <template v-else>
          <div class="payee">
            <span>到账支付宝</span>
            <b>{{ alipay.real_name }} · {{ alipay.alipay_account }}</b>
          </div>

          <label class="field-label">提现金额</label>
          <div class="amount-input" :class="{ disabled: belowMin }">
            <span class="cny">¥</span>
            <input
              :value="amount" type="text" inputmode="decimal"
              :disabled="belowMin"
              :placeholder="belowMin ? `余额不足 ¥${MIN_AMOUNT}` : `最低 ${MIN_AMOUNT}，${STEP} 的整数倍`"
              @input="onAmountInput"
            />
            <button class="all" type="button" :disabled="belowMin" @click="fillAll">全部</button>
          </div>
          <p class="amount-tip" :class="{ err: belowMin || (amount !== '' && !amountValid) }">{{ amountTip }}</p>

          <div class="quicks">
            <button
              v-for="q in [50, 100, 200, 500]" :key="q" type="button" class="quick"
              :disabled="q > maxWithdrawable" @click="amount = String(q)"
            >¥{{ q }}</button>
          </div>

          <div class="sheet-note">
            可提现余额 ¥{{ money(wallet.balance) }}<template v-if="!belowMin">，本次最多可提 ¥{{ money(maxWithdrawable) }}</template>
          </div>

          <button class="btn btn-p sheet-btn" type="button" :disabled="!canSubmit" @click="submitWithdraw">
            {{ submitting ? '提交中…' : (belowMin ? `余额不足 ¥${MIN_AMOUNT}` : '申请提现') }}
          </button>
          <p class="arrival">提交后预计 {{ ARRIVAL_WORKDAYS }} 个工作日内到账</p>
        </template>
      </div>
    </div>

    <TabBar />
  </div>
</template>

<style scoped>
.wallet-card { background: #fff; border: 1px solid var(--line); border-radius: 11px; padding: 18px; margin: 14px; box-shadow: var(--sh); }
.wallet-card label { font-size: 10px; color: var(--ink-3); }
.wallet-card b { display: block; font-size: 30px; font-weight: 800; letter-spacing: -1px; margin: 4px 0 14px; }
.wallet-card .btn { padding: 10px; width: 130px; }
.pending-tip { font-size: 10px; color: var(--accent); margin: 10px 0 0; }
.wallet-stats { display: flex; gap: 9px; margin: 0 14px 14px; }
.wallet-stat { flex: 1; background: #fff; border: 1px solid var(--line-soft); border-radius: 10px; padding: 11px; text-align: center; }
.wallet-stat b { display: block; font-size: 15px; font-weight: 800; }
.wallet-stat span { font-size: 9px; color: var(--ink-3); }
.brand { color: var(--brand); } .accent { color: var(--accent); }

.state { text-align: center; color: var(--ink-3); font-size: 12px; padding: 30px 14px; }
.retry { margin-left: 8px; border: none; background: none; color: var(--brand); font-size: 12px; font-weight: 700; cursor: pointer; }

.bills { padding: 0 14px; display: flex; flex-direction: column; gap: 8px; }
.bill { background: #fff; border: 1px solid var(--line-soft); border-radius: 10px; padding: 11px; display: flex; align-items: center; gap: 10px; }
.bill .bi { width: 32px; height: 32px; border-radius: 9px; background: var(--brand-soft); color: var(--brand); display: flex; align-items: center; justify-content: center; flex: none; }
.bill .bi.out { background: #F2F3F6; color: var(--ink-3); }
.bill .bi .icon { width: 16px; height: 16px; }
.bill-info { flex: 1; min-width: 0; }
.bill-info b { font-size: 11px; display: flex; align-items: center; gap: 6px; }
.bill-info span { font-size: 9px; color: var(--ink-3); }
.bill-amt { font-size: 12px; font-weight: 800; flex: none; }
.bill-amt.plus { color: var(--accent); }

.wd-tag { font-style: normal; font-size: 9px; font-weight: 700; padding: 1px 6px; border-radius: 5px; }
.wd-pending { background: #FFF3E6; color: #D97706; }
.wd-paid { background: #E8F7EE; color: #15803D; }
.wd-rejected { background: #FDECEC; color: #DC2626; }

/* 提现弹层 */
.mask { position: fixed; inset: 0; background: rgba(17,19,28,.45); z-index: 200; display: flex; align-items: flex-end; }
.sheet { width: 100%; background: #fff; border-radius: 18px 18px 0 0; padding: 18px 18px 28px; max-height: 88vh; overflow-y: auto; padding-bottom: calc(28px + env(safe-area-inset-bottom, 0px)); }
.sheet-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
.sheet-head b { font-size: 15px; font-weight: 800; }
.sheet-close { border: none; background: none; font-size: 16px; color: var(--ink-3); cursor: pointer; padding: 4px; }
.sheet-state { text-align: center; color: var(--ink-3); font-size: 12px; padding: 24px 0; }

.guide { text-align: center; padding: 8px 4px 18px; }
.guide-icon { width: 56px; height: 56px; border-radius: 16px; background: var(--brand-soft); color: var(--brand); display: flex; align-items: center; justify-content: center; margin: 0 auto 12px; }
.guide-icon .icon { width: 26px; height: 26px; }
.guide h3 { font-size: 15px; font-weight: 800; margin: 0 0 8px; }
.guide p { font-size: 12px; color: var(--ink-3); line-height: 1.7; margin: 0; }

.payee { background: var(--bg); border-radius: 10px; padding: 11px 12px; display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 16px; }
.payee span { font-size: 11px; color: var(--ink-3); flex: none; }
.payee b { font-size: 12px; font-weight: 700; text-align: right; word-break: break-all; }

.field-label { font-size: 11px; font-weight: 700; color: var(--ink-2); display: block; margin-bottom: 8px; }
.amount-input { display: flex; align-items: center; gap: 8px; border: 1px solid var(--line); border-radius: 11px; padding: 0 12px; height: 52px; }
.amount-input .cny { font-size: 18px; font-weight: 800; color: var(--ink-2); }
.amount-input input { flex: 1; min-width: 0; border: none; outline: none; background: transparent; font-size: 22px; font-weight: 800; letter-spacing: -.5px; }
.amount-input .all { border: none; background: var(--brand-soft); color: var(--brand); font-size: 11px; font-weight: 700; padding: 5px 10px; border-radius: 7px; cursor: pointer; flex: none; }
.amount-input .all:disabled { opacity: .45; cursor: not-allowed; }
.amount-input.disabled { background: #FAFAFC; }
.amount-input.disabled input { color: var(--ink-3); }
.amount-tip { font-size: 10px; color: var(--ink-3); margin: 8px 0 0; }
.amount-tip.err { color: #DC2626; }
.quicks { display: flex; gap: 8px; margin-top: 14px; }
.quick { flex: 1; border: 1px solid var(--line); background: #fff; border-radius: 9px; padding: 9px 0; font-size: 12px; font-weight: 700; color: var(--ink-2); cursor: pointer; }
.quick:disabled { opacity: .4; cursor: not-allowed; }
.sheet-note { font-size: 10px; color: var(--ink-3); margin-top: 12px; }
.sheet-btn { width: 100%; margin-top: 18px; padding: 13px; }
.sheet-btn:disabled { opacity: .45; cursor: not-allowed; }
.arrival { text-align: center; font-size: 10px; color: var(--ink-3); margin: 10px 0 0; }
</style>
