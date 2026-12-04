<script setup>
import TabBar from '@/components/TabBar.vue'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import StatusTag from '@/components/StatusTag.vue'
import AppButton from '@/components/AppButton.vue'
import { useTasksStore } from '@/stores/tasks'
import { tasksApi } from '@/api/modules/tasks'
import { communityApi } from '@/api/modules/community'

const router = useRouter()
const store = useTasksStore()

/** tab 与订单状态的映射（与后端 ORDER_STATUS 对齐） */
const TAB_DEFS = [
  { label: '全部', statuses: null },
  { label: '待接单', statuses: ['applied', 'selected'] },
  { label: '待拍摄', statuses: ['shipped', 'shooting'] },
  { label: '待审核', statuses: ['submitted'] },
  { label: '待寄回', statuses: ['returning'] },
  { label: '已完成', statuses: ['completed'] },
]
const activeTab = ref('全部')
const publishing = ref(false)
const STEP_LABELS = ['报名', '发货', '拍摄', '审核', '完成']
const STATUS_STEP = { applied: 1, selected: 2, shipped: 2, shooting: 3, submitted: 4, returning: 5, completed: 5 }

// 演示数据：接口无数据时回落，保证页面可看
const DEMO_ORDERS = [
  { id: 'd1', taskId: null, title: '蓝色碎花连衣裙', merchant: '烟雨楼台服饰', commission: 180, status: 'shooting', thumb: 'th-1', icon: 'g-dress', cover_url: '' },
  { id: 'd2', taskId: null, title: '复古哑光口红套装', merchant: '花颜美妆', commission: 260, status: 'submitted', thumb: 'th-2', icon: 'g-lipstick', cover_url: '' },
  { id: 'd3', taskId: null, title: '珍珠耳环 · 平铺特写', merchant: '初见饰品', commission: 90, status: 'returning', thumb: 'th-3', icon: 'g-ring', cover_url: '' },
  { id: 'd4', taskId: null, title: '亚麻托特包 · 通勤搭配', merchant: '简物生活', commission: 150, status: 'completed', thumb: 'th-5', icon: 'g-bag', cover_url: '' },
]

/** 归一化：兼容后端嵌套 task 结构与演示数据 */
const orders = computed(() => {
  const real = store.orders
  if (!real.length) return DEMO_ORDERS
  return real.map((o) => ({
    id: o.id,
    taskId: o.task?.id || o.task_id || null,
    title: o.task?.title || o.title || '任务',
    merchant: o.task?.merchant_name || o.merchant || '',
    commission: o.task?.commission || o.commission || 0,
    status: o.status,
    step: STATUS_STEP[o.status] || 1,
    done: o.status === 'completed',
    thumb: o.thumb || 'th-1',
    icon: o.icon || 'g-dress',
    cover_url: o.task?.cover_url || o.cover_url || '',
    isApplication: false,
  }))
})

/**
 * 我的报名：尚未派单的报名（pending / rejected）不在 /orders 里，
 * 必须单独取，否则任务大厅显示「已报名」但我的任务看不到。
 * 已 accepted 的报名会生成订单，由 orders 展示，这里排除避免重复。
 */
const applications = ref([])

const applicationItems = computed(() => applications.value
  .filter((a) => a.status !== 'accepted')
  .map((a) => {
    const t = a.task || {}
    return {
      id: `app-${a.id}`,
      appId: a.id,
      taskId: t.id || null,
      title: t.title || '任务',
      merchant: t.merchant_name || '',
      commission: t.commission || 0,
      // pending 归入「待接单」，rejected 也归待接单并显示已拒绝标签
      status: a.status === 'rejected' ? 'rejected' : 'applied',
      appStatus: a.status,
      appStatusLabel: a.status_label || (a.status === 'rejected' ? '已拒绝' : '待审核'),
      step: 1,
      done: false,
      thumb: 'th-1',
      icon: 'g-dress',
      cover_url: t.cover_url || '',
      isApplication: true,
    }
  }))

/** 合并订单 + 报名（报名在前，按时间近似排序） */
const allItems = computed(() => [...applicationItems.value, ...orders.value])

function ordersFor(tabDef) {
  const list = tabDef.statuses
    ? allItems.value.filter((o) => tabDef.statuses.includes(o.status))
    : allItems.value
  return list
}

const tabCount = (tabDef) => ordersFor(tabDef).length
const visibleOrders = computed(() => {
  const t = TAB_DEFS.find((d) => d.label === activeTab.value) || TAB_DEFS[0]
  return ordersFor(t)
})

/** 点击卡片 → 已派单进订单详情；纯报名进任务详情 */
function goDetail(item) {
  if (item.isApplication) {
    // 带 from=tasks，任务详情页的返回才能回到本列表而不是首页
    if (item.taskId) router.push({ path: `/m/task/${item.taskId}`, query: { from: 'tasks' } })
    return
  }
  if (item.id) {
    router.push(`/m/order/${item.id}`)
    return
  }
  toast('订单信息加载中')
}

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

async function loadApplications() {
  try {
    const data = await tasksApi.getApplications()
    applications.value = Array.isArray(data) ? data : (data?.items || data?.results || [])
  } catch (e) {
    applications.value = []
  }
}

/** 发社区：以该订单成片为内容发一条帖子（关联 order_id，后端会做幂等/内容校验） */
async function goPublishCommunity(order) {
  if (publishing.value) return
  publishing.value = true
  try {
    await communityApi.createPost({
      title: `${order.title} · 拍摄分享`,
      content: `完成「${order.title}」的拍摄，实拍效果分享给大家～`,
      images: order.cover_url ? [order.cover_url] : [],
      order_id: typeof order.id === 'number' ? order.id : null,
    })
    toast('已发布到社区')
    router.push('/m/community')
  } catch (e) {
    toast(e?.message || '发布失败，请稍后重试')
  } finally {
    publishing.value = false
  }
}

onMounted(() => {
  store.fetchOrders().catch(() => {})
  loadApplications()
})
</script>

<template>
  <div class="page">
    <div class="nav">
      <div class="nav-title">我的任务</div>
      <button class="nav-act" type="button" @click="toast('暂无新消息')"><svg class="icon"><use href="#i-bell" /></svg></button>
    </div>

    <div class="status-tabs noscroll">
      <button
        v-for="t in TAB_DEFS" :key="t.label" type="button"
        :class="{ active: activeTab === t.label }" @click="activeTab = t.label"
      >{{ t.label }}<i v-if="tabCount(t)" class="cnt">{{ tabCount(t) }}</i></button>
    </div>

    <div class="my-list">
      <div
        v-for="order in visibleOrders" :key="order.id"
        class="my-card" role="button" tabindex="0"
        @click="goDetail(order)" @keydown.enter="goDetail(order)"
      >
        <div class="my-head">
          <div class="my-thumb" :class="order.thumb">
            <img v-if="order.cover_url" :src="order.cover_url" :alt="order.title" loading="lazy" />
            <svg v-else><use :href="`#${order.icon}`" /></svg>
          </div>
          <div class="my-info">
            <b>{{ order.title }}</b>
            <span>{{ order.merchant ? order.merchant + ' · ' : '' }}¥{{ order.commission }}</span>
          </div>
          <StatusTag :value="order.status" />
          <svg class="icon chev"><use href="#i-right" /></svg>
        </div>
        <div class="steps">
          <div
            v-for="(label, i) in STEP_LABELS" :key="label"
            class="step" :class="{ done: i + 1 < order.step || order.done, now: i + 1 === order.step && !order.done }"
          >
            <i><svg v-if="i + 1 < order.step || order.done" class="icon"><use href="#i-check" /></svg><template v-else>{{ i + 1 }}</template></i>
            <em>{{ label }}</em>
          </div>
        </div>
        <div class="my-act" @click.stop>
          <!-- 纯报名（未派单）：只展示状态，不做订单动作 -->
          <template v-if="order.isApplication">
            <span class="mini muted" :class="{ warn: order.appStatus === 'pending' }">{{ order.appStatusLabel }}</span>
            <AppButton variant="line" size="sm" @click="goDetail(order)">查看任务</AppButton>
          </template>
          <template v-else-if="order.status === 'shooting'">
            <AppButton variant="line" size="sm" @click="router.push(`/m/order/${order.id}`)">物流</AppButton>
            <AppButton size="sm" @click="goPublishCommunity(order)">发社区</AppButton>
          </template>
          <AppButton v-else-if="order.status === 'submitted'" variant="line" size="sm" @click="router.push(`/m/order/${order.id}`)">查看提交</AppButton>
          <AppButton v-else-if="order.status === 'returning'" size="sm" @click="router.push(`/m/order/${order.id}`)">填写单号</AppButton>
          <template v-else-if="order.done">
            <span class="mini muted paid">¥{{ order.commission }} 已到账</span>
            <AppButton variant="line" size="sm" @click="goPublishCommunity(order)">发社区</AppButton>
          </template>
        </div>
      </div>
      <div v-if="!visibleOrders.length" class="empty">该状态下暂无任务</div>
    </div>

    <TabBar />
  </div>
</template>

<style scoped>
.status-tabs { display: flex; gap: 16px; padding: 0 14px; background: #fff; border-bottom: 1px solid var(--line); position: sticky; top: 50px; z-index: 14; }
.status-tabs button { font-size: 12px; color: var(--ink-3); padding: 12px 0 10px; border: none; border-bottom: 2px solid transparent; background: transparent; white-space: nowrap; cursor: pointer; font-weight: 600; font-family: inherit; display: inline-flex; align-items: center; gap: 4px; }
.status-tabs button.active { color: var(--brand); border-color: var(--brand); }
.status-tabs .cnt { font-size: 9px; font-weight: 700; background: var(--accent-soft); color: var(--accent); border-radius: 8px; padding: 1px 5px; line-height: 1.2; font-style: normal; }
.status-tabs button.active .cnt { background: var(--brand-soft); color: var(--brand); }
.my-list { padding: 12px 14px 90px; display: flex; flex-direction: column; gap: 10px; }
.my-card { background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 13px; cursor: pointer; transition: background .15s; }
.my-card:active { background: #FCFCFE; }
.my-head { display: flex; gap: 10px; align-items: center; }
.my-thumb { width: 48px; height: 48px; border-radius: 8px; display: flex; align-items: center; justify-content: center; flex: none; overflow: hidden; }
.my-thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
.my-thumb svg { width: 28px; height: 28px; stroke: currentColor; fill: none; stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round; }
.th-1 { background: #E8EDF9; color: #5672A8; } .th-2 { background: #F9E9E4; color: #C4654A; }
.th-3 { background: #F6E9EE; color: #B96A86; } .th-5 { background: #EDEAF8; color: #7B6CB3; }
.my-info { flex: 1; min-width: 0; }
.my-info b { font-size: 12px; display: block; }
.my-info span { font-size: 10px; color: var(--ink-3); }
.chev { width: 14px; height: 14px; color: var(--ink-3); flex: none; }
.steps { display: flex; margin: 14px 0 10px; }
.step { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 4px; position: relative; }
.step i { width: 18px; height: 18px; border-radius: 50%; background: #EFF0F4; color: var(--ink-3); font-size: 9px; font-style: normal; font-weight: 700; display: flex; align-items: center; justify-content: center; position: relative; z-index: 2; }
.step.done i { background: var(--brand); color: #fff; }
.step.now i { background: var(--accent); color: #fff; }
.step .icon { width: 11px; height: 11px; }
.step:after { content: ""; position: absolute; top: 8px; left: 50%; width: 100%; height: 2px; background: #EFF0F4; z-index: 1; }
.step:last-child:after { display: none; }
.step.done:after { background: var(--brand); }
.step em { font-size: 9px; color: var(--ink-3); font-style: normal; white-space: nowrap; }
.my-act { display: flex; gap: 7px; justify-content: flex-end; border-top: 1px solid var(--line); padding-top: 10px; align-items: center; }
.paid { margin-right: auto; }
.empty { text-align: center; color: var(--ink-3); font-size: 12px; padding: 50px 0; }
</style>
