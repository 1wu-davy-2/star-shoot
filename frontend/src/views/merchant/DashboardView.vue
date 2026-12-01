<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import TaskPublishView from './TaskPublishView.vue'

const router = useRouter()
const activePage = ref('overview')
// TODO: 商家端数据概览对接统计接口（/merchant/dashboard 等，待后端确认）
const stats = [
  { label: '本月曝光量', value: '12,840', sub: '较上月 +12.4%', up: true, icon: 'i-star', tone: 'p' },
  { label: '进行中任务', value: '8', sub: '2 个待审核报名', up: false, icon: 'i-list', tone: 'o' },
  { label: '本月结算', value: '¥6,420', sub: '较上月 +8.1%', up: true, icon: 'i-coin', tone: 'g' },
  { label: '合作达人', value: '36', sub: '新增 5 人', up: true, icon: 'i-users', tone: 'b' },
]

const todos = [
  { title: '待处理报名', desc: '12 条达人报名等待审核', num: 12, icon: 'i-user' },
  { title: '待确认成片', desc: '4 个订单成片等待验收', num: 4, icon: 'i-camera' },
  { title: '待寄回商品', desc: '3 件样品在途中', num: 3, icon: 'i-box' },
]

const recentTasks = [
  { title: '蓝色碎花连衣裙 · 买家秀', status: '招募中', commission: '¥180', applied: 8, tone: 'green' },
  { title: '复古哑光口红套装 · 种草', status: '进行中', commission: '¥260', applied: 15, tone: 'orange' },
  { title: '珍珠耳环 · 平铺特写', status: '待审核', commission: '¥90', applied: 5, tone: 'gray' },
  { title: '轻智能运动手环 · 短视频', status: '已结算', commission: '¥320', applied: 3, tone: 'purple' },
]

const chartBars = [42, 58, 35, 72, 64, 88, 76, 95, 68, 82, 60, 74]

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}
</script>

<template>
  <div class="merchant-shell">
    <aside class="sidebar">
      <div class="logo">
        <span class="logo-mark"><svg class="icon"><use href="#i-camera" /></svg></span>
        <div><b>星拍商家</b><small>StarPick Merchant</small></div>
      </div>
      <div class="side-nav">
        <div class="side-nav-label">工作台</div>
        <div class="side-nav-item" :class="{ active: activePage === 'overview' }" @click="activePage = 'overview'"><svg class="icon"><use href="#i-home" /></svg>数据概览</div>
        <div class="side-nav-item" :class="{ active: activePage === 'publish' }" @click="activePage = 'publish'"><svg class="icon"><use href="#i-plus" /></svg>发布任务</div>
        <div class="side-nav-item" @click="toast('任务管理（演示）')"><svg class="icon"><use href="#i-list" /></svg>任务管理</div>
        <div class="side-nav-label">业务管理</div>
        <div class="side-nav-item" @click="toast('达人管理（演示）')"><svg class="icon"><use href="#i-users" /></svg>达人管理</div>
        <div class="side-nav-item" @click="toast('寄送管理（演示）')"><svg class="icon"><use href="#i-box" /></svg>寄送管理</div>
        <div class="side-nav-item" @click="toast('结算中心（演示）')"><svg class="icon"><use href="#i-wallet" /></svg>结算中心</div>
        <div class="side-nav-label">账户</div>
        <div class="side-nav-item" @click="toast('账户设置（演示）')"><svg class="icon"><use href="#i-setting" /></svg>账户设置</div>
      </div>
      <div class="side-foot">
        <div class="help" @click="toast('帮助中心（演示）')"><svg class="icon"><use href="#i-help" /></svg>帮助与客服</div>
        <div class="side-user"><div class="av">雨</div><div><b>烟雨楼台服饰</b><span>企业已认证</span></div></div>
      </div>
    </aside>

    <main class="main">
      <header class="topbar">
        <div class="crumb">工作台 / <b>{{ activePage === 'publish' ? '发布任务' : '数据概览' }}</b></div>
        <div class="top-actions">
          <button class="icon-btn" type="button" @click="toast('暂无新消息')"><svg class="icon"><use href="#i-bell" /></svg><i class="badge"></i></button>
          <div class="avatar">雨</div>
        </div>
      </header>

      <div class="content">
        <TaskPublishView v-if="activePage === 'publish'" @close="activePage = 'overview'" />
        <div v-if="activePage === 'overview'" class="page-head">
          <div><h1>数据概览</h1><p>早上好，以下是你店铺的经营概况</p></div>
          <button class="btn btn-primary" type="button" @click="activePage = 'publish'"><svg class="icon"><use href="#i-plus" /></svg>发布任务</button>
        </div>

        <div v-show="activePage === 'overview'" class="stats">
          <div v-for="s in stats" :key="s.label" class="stat">
            <div class="stat-ico" :class="s.tone"><svg class="icon"><use :href="`#${s.icon}`" /></svg></div>
            <div><label>{{ s.label }}</label><b>{{ s.value }}</b><span class="sub" :class="s.up ? 'up' : ''">{{ s.sub }}</span></div>
          </div>
        </div>

        <div v-show="activePage === 'overview'" class="grid-2">
          <section class="card pad">
            <h3 class="panel-title">近 12 个月任务曝光 <span>单位：次</span></h3>
            <div class="chart">
              <div v-for="(h, i) in chartBars" :key="i" class="bar-col"><i :style="{ height: `${h}%` }"></i></div>
            </div>
            <div class="chart-labels"><span>1月</span><span>4月</span><span>7月</span><span>10月</span><span>12月</span></div>
          </section>
          <section class="card pad">
            <h3 class="panel-title">待办事项 <span>及时处理</span></h3>
            <div class="todo">
              <div v-for="t in todos" :key="t.title" class="todo-item" @click="toast(`${t.title}（演示）`)">
                <div class="todo-ico"><svg class="icon"><use :href="`#${t.icon}`" /></svg></div>
                <div><b>{{ t.title }}</b><span>{{ t.desc }}</span></div>
                <div class="num">{{ t.num }}</div>
              </div>
            </div>
          </section>
        </div>

        <section v-show="activePage === 'overview'" class="card pad">
          <h3 class="panel-title">最近任务 <span>共 4 条</span></h3>
          <div class="table-wrap">
            <table>
              <thead><tr><th>任务名称</th><th>状态</th><th>佣金</th><th>报名人数</th><th>操作</th></tr></thead>
              <tbody>
                <tr v-for="t in recentTasks" :key="t.title">
                  <td><b>{{ t.title }}</b></td>
                  <td><span class="tag" :class="t.tone">{{ t.status }}</span></td>
                  <td>{{ t.commission }}</td>
                  <td>{{ t.applied }} 人</td>
                  <td><span class="link" @click="toast('查看详情（演示）')">查看</span></td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </main>
  </div>
</template>

<style scoped>
.merchant-shell { display: flex; min-height: 100vh; width: 100%; background: var(--bg); }
.sidebar { width: 228px; background: #1F1D35; color: #fff; flex: none; display: flex; flex-direction: column; position: sticky; top: 0; height: 100vh; }
.logo { height: 72px; display: flex; align-items: center; gap: 10px; padding: 0 22px; border-bottom: 1px solid rgba(255,255,255,.08); }
.logo-mark { width: 32px; height: 32px; border-radius: 10px; background: var(--brand); color: #fff; display: flex; align-items: center; justify-content: center; }
.logo b { font-size: 17px; letter-spacing: .5px; }
.logo small { display: block; font-size: 10px; opacity: .45; font-weight: 400; }
.side-nav { flex: 1; padding: 18px 12px; overflow-y: auto; }
.side-nav-label { font-size: 10px; opacity: .4; padding: 0 12px; margin: 14px 0 8px; letter-spacing: 1px; font-weight: 700; }
.side-nav-item { display: flex; align-items: center; gap: 11px; padding: 11px 12px; border-radius: 11px; cursor: pointer; color: rgba(255,255,255,.68); font-size: 13px; font-weight: 600; margin-bottom: 3px; }
.side-nav-item:hover { background: rgba(255,255,255,.06); color: #fff; }
.side-nav-item.active { background: rgba(109,92,231,.22); color: #fff; }
.side-foot { padding: 14px; border-top: 1px solid rgba(255,255,255,.08); }
.help { display: flex; align-items: center; gap: 9px; font-size: 12px; color: rgba(255,255,255,.6); padding: 8px 10px; cursor: pointer; border-radius: 9px; }
.side-user { display: flex; align-items: center; gap: 10px; padding: 10px; margin-top: 8px; background: rgba(255,255,255,.06); border-radius: 11px; }
.side-user .av { width: 34px; height: 34px; border-radius: 10px; background: #FFB27A; color: #7A3B12; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 13px; }
.side-user b { font-size: 12px; display: block; }
.side-user span { font-size: 10px; opacity: .55; }

.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.topbar { height: 72px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; justify-content: space-between; padding: 0 28px; position: sticky; top: 0; z-index: 20; }
.crumb { font-size: 13px; color: var(--ink-3); }
.crumb b { color: var(--ink); }
.top-actions { display: flex; align-items: center; gap: 12px; }
.icon-btn { width: 36px; height: 36px; border-radius: 10px; border: 1px solid var(--line); background: #fff; display: flex; align-items: center; justify-content: center; color: var(--ink-2); position: relative; }
.badge { position: absolute; top: 5px; right: 5px; width: 7px; height: 7px; background: var(--accent); border-radius: 50%; border: 1.5px solid #fff; }
.avatar { width: 36px; height: 36px; border-radius: 10px; background: #FFB27A; color: #7A3B12; display: flex; align-items: center; justify-content: center; font-weight: 800; }
.content { padding: 26px 28px 40px; flex: 1; }
.page-head { display: flex; align-items: flex-end; justify-content: space-between; margin-bottom: 20px; }
.page-head h1 { font-size: 22px; font-weight: 800; letter-spacing: -.3px; }
.page-head p { margin: 0; color: var(--ink-3); font-size: 12px; }
.btn { border: none; border-radius: 10px; padding: 10px 16px; font-size: 12px; font-weight: 700; display: inline-flex; align-items: center; gap: 6px; width: auto; flex: none; cursor: pointer; }
.btn-primary { background: var(--brand); color: #fff; }

.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 18px; }
.stat { background: #fff; border: 1px solid var(--line-soft); border-radius: var(--r); padding: 18px; box-shadow: var(--sh); display: flex; align-items: flex-start; gap: 14px; }
.stat-ico { width: 42px; height: 42px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex: none; }
.stat-ico.p { background: var(--brand-soft); color: var(--brand); } .stat-ico.o { background: var(--accent-soft); color: var(--accent); }
.stat-ico.g { background: var(--success-soft); color: var(--success); } .stat-ico.b { background: #E9F1FF; color: #4A82F5; }
.stat label { font-size: 11px; color: var(--ink-3); display: block; margin-bottom: 5px; }
.stat b { font-size: 25px; font-weight: 800; letter-spacing: -.5px; line-height: 1.1; }
.stat .sub { font-size: 10px; color: var(--ink-3); margin-top: 5px; display: block; }
.stat .sub.up { color: var(--success); }

.grid-2 { display: grid; grid-template-columns: 1.65fr 1fr; gap: 16px; margin-bottom: 18px; }
.panel-title { font-size: 15px; font-weight: 700; margin: 0 0 16px; display: flex; align-items: center; justify-content: space-between; }
.panel-title span { font-size: 11px; color: var(--ink-3); font-weight: 500; }
.chart { width: 100%; height: 220px; display: flex; align-items: flex-end; gap: 10px; padding: 10px 8px 0; }
.bar-col { flex: 1; height: 100%; display: flex; align-items: flex-end; }
.bar-col i { width: 100%; background: var(--brand-soft); border-radius: 6px 6px 0 0; display: block; }
.bar-col:nth-child(even) i { background: var(--brand); opacity: .7; }
.chart-labels { display: flex; justify-content: space-between; font-size: 10px; color: var(--ink-3); padding: 0 8px; margin-top: 6px; }
.todo { display: flex; flex-direction: column; gap: 10px; }
.todo-item { display: flex; align-items: center; gap: 12px; padding: 12px; border: 1px solid var(--line); border-radius: 11px; cursor: pointer; }
.todo-item:hover { border-color: var(--brand); background: #FBFAFF; }
.todo-ico { width: 36px; height: 36px; border-radius: 10px; background: var(--brand-soft); color: var(--brand); display: flex; align-items: center; justify-content: center; flex: none; }
.todo-item b { font-size: 13px; display: block; }
.todo-item span { font-size: 10px; color: var(--ink-3); }
.todo-item .num { margin-left: auto; font-size: 18px; font-weight: 800; color: var(--brand); }

.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th { text-align: left; padding: 12px 14px; background: var(--bg); color: var(--ink-3); font-weight: 600; font-size: 11px; white-space: nowrap; border-bottom: 1px solid var(--line); }
td { padding: 13px 14px; border-bottom: 1px solid var(--line-soft); }
tbody tr:last-child td { border-bottom: none; }
.link { color: var(--brand); font-weight: 600; cursor: pointer; }

@media (max-width: 900px) {
  .sidebar { display: none; }
  .stats { grid-template-columns: repeat(2, 1fr); }
  .grid-2 { grid-template-columns: 1fr; }
}
</style>
