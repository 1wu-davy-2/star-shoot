<script setup>
import TabBar from '@/components/TabBar.vue'
import { useRouter } from 'vue-router'
import { TXN_TYPE_LABELS, labelOf } from '@/constants/enums'

const router = useRouter()
// TODO: 余额与明细对接 GET /api/v1/wallet/ 与 /api/v1/wallet/transactions

const BILLS = [
  { title: '任务佣金 · 亚麻托特包', time: '11-26 14:32', amount: '+¥150.00', type: 'commission_in', icon: 'i-coin' },
  { title: '任务佣金 · 口红套装', time: '11-22 09:18', amount: '+¥260.00', type: 'commission_in', icon: 'i-coin' },
  { title: '提现到支付宝', time: '11-20 20:05', amount: '-¥800.00', type: 'withdraw', icon: 'i-wallet' },
  { title: '任务佣金 · 珍珠耳环', time: '11-10 16:52', amount: '+¥90.00', type: 'commission_in', icon: 'i-coin' },
]

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}
</script>

<template>
  <div class="page">
    <div class="nav">
      <button class="nav-back" type="button" @click="router.push('/m/me')"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">我的钱包</div>
      <button class="nav-act" type="button" @click="toast('支付宝：王小明 138****8000')"><svg class="icon"><use href="#i-wallet" /></svg></button>
    </div>

    <div class="wallet-card">
      <label>可提现余额（元）</label>
      <b>1,280.00</b>
      <button class="btn btn-p" type="button" @click="toast('已提交提现申请（演示）')">提现到支付宝</button>
    </div>

    <div class="wallet-stats">
      <div class="wallet-stat"><b class="brand">¥3,460</b><span>累计收益</span></div>
      <div class="wallet-stat"><b class="accent">¥480</b><span>待入账</span></div>
      <div class="wallet-stat"><b>28</b><span>完成单</span></div>
    </div>

    <div class="sec">收支明细</div>
    <div class="bills">
      <div v-for="bill in BILLS" :key="bill.title" class="bill">
        <div class="bi" :class="{ out: bill.type === 'withdraw' }"><svg class="icon"><use :href="`#${bill.icon}`" /></svg></div>
        <div class="bill-info"><b>{{ bill.title }}</b><span>{{ labelOf(TXN_TYPE_LABELS, bill.type) }} · {{ bill.time }}</span></div>
        <div class="bill-amt" :class="{ plus: bill.type !== 'withdraw' }">{{ bill.amount }}</div>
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
.wallet-stats { display: flex; gap: 9px; margin: 0 14px 14px; }
.wallet-stat { flex: 1; background: #fff; border: 1px solid var(--line-soft); border-radius: 10px; padding: 11px; text-align: center; }
.wallet-stat b { display: block; font-size: 15px; font-weight: 800; }
.wallet-stat span { font-size: 9px; color: var(--ink-3); }
.brand { color: var(--brand); } .accent { color: var(--accent); }
.bills { padding: 0 14px; display: flex; flex-direction: column; gap: 8px; }
.bill { background: #fff; border: 1px solid var(--line-soft); border-radius: 10px; padding: 11px; display: flex; align-items: center; gap: 10px; }
.bill .bi { width: 32px; height: 32px; border-radius: 9px; background: var(--brand-soft); color: var(--brand); display: flex; align-items: center; justify-content: center; flex: none; }
.bill .bi.out { background: #F2F3F6; color: var(--ink-3); }
.bill .bi .icon { width: 16px; height: 16px; }
.bill-info { flex: 1; min-width: 0; }
.bill-info b { font-size: 11px; display: block; }
.bill-info span { font-size: 9px; color: var(--ink-3); }
.bill-amt { font-size: 12px; font-weight: 800; }
.bill-amt.plus { color: var(--accent); }
</style>
