<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import NoticeAdminView from './NoticeAdminView.vue'
import AuditLogView from './AuditLogView.vue'
import TaskReviewView from './TaskReviewView.vue'
import WithdrawalAdminView from './WithdrawalAdminView.vue'

const router = useRouter()

/**
 * 管理端页面内菜单切换（不新增路由）：
 * overview 平台总览 / notices 公告管理 / logs 修改日志
 */
const MENUS = {
  overview: { title: '平台总览', group: '运营中心' },
  notices: { title: '公告管理', group: '运营中心' },
  logs: { title: '修改日志', group: '运营中心' },
  tasks: { title: '任务审核', group: '运营中心' },
  withdrawals: { title: '资金管理', group: '运营支撑' },
}

const activeMenu = ref('overview')
const currentMenu = computed(() => MENUS[activeMenu.value] || MENUS.overview)

function switchMenu(key) {
  activeMenu.value = key
}

// TODO: 管理端平台总览对接统计与审核接口，具体端点待后端确认
const stats = [
  { label: '平台累计交易', value: '¥286.4万', sub: '本月 +12.8%', up: true, icon: 'i-coin', tone: 'p' },
  { label: '入驻商家', value: '124', sub: '待审核 6 家', up: false, icon: 'i-box', tone: 'o' },
  { label: '活跃达人', value: '1,860', sub: '本月新增 132', up: true, icon: 'i-users', tone: 'g' },
  { label: '待审内容', value: '18', sub: '含 3 条风险内容', up: false, icon: 'i-shield', tone: 'b' },
]

const todos = [
  { title: '商家资质审核', desc: '新入驻商家资质待核验', num: 6, icon: 'i-box' },
  { title: '任务合规审核', desc: '新发布任务内容审核', num: 9, icon: 'i-list' },
  { title: '社区内容复审', desc: '敏感内容进入人工复审', num: 3, icon: 'i-chat' },
  { title: '纠纷仲裁', desc: '待处理争议订单', num: 2, icon: 'i-help' },
]

const chartBars = [52, 68, 74, 62, 88, 96, 82]

const merchants = [
  { name: '烟雨楼台服饰旗舰店', contact: '陈雨 · 138****1024', time: '10 分钟前', status: '待审核', tone: 'orange' },
  { name: '花颜美妆官方店', contact: '李妍 · 139****7788', time: '1 小时前', status: '已通过', tone: 'green' },
  { name: '初见饰品工作室', contact: '周初 · 137****3344', time: '3 小时前', status: '待审核', tone: 'orange' },
  { name: '简物生活家居', contact: '吴简 · 186****2210', time: '昨天', status: '已拒绝', tone: 'red' },
]

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}
</script>

<template>
  <div class="admin-shell">
    <aside class="sidebar">
      <div class="logo">
        <span class="logo-mark"><svg class="icon"><use href="#i-camera" /></svg></span>
        <div><b>星拍管理后台</b><small>StarPick Admin</small></div>
      </div>
      <div class="side-nav">
        <div class="side-nav-label">总览</div>
        <div class="side-nav-item" :class="{ active: activeMenu === 'overview' }" @click="switchMenu('overview')"><svg class="icon"><use href="#i-home" /></svg>平台总览</div>
        <div class="side-nav-label">审核管理</div>
        <div class="side-nav-item" @click="toast('商家审核（演示）')"><svg class="icon"><use href="#i-box" /></svg>商家审核</div>
        <div class="side-nav-item" @click="toast('达人管理（演示）')"><svg class="icon"><use href="#i-users" /></svg>达人管理</div>
        <div class="side-nav-item" :class="{ active: activeMenu === 'tasks' }" @click="switchMenu('tasks')"><svg class="icon"><use href="#i-list" /></svg>任务审核</div>
        <div class="side-nav-item" @click="toast('内容审核（演示）')"><svg class="icon"><use href="#i-shield" /></svg>内容审核</div>
        <div class="side-nav-label">运营支撑</div>
        <div class="side-nav-item" :class="{ active: activeMenu === 'notices' }" @click="switchMenu('notices')"><svg class="icon"><use href="#i-bell" /></svg>公告管理</div>
        <div class="side-nav-item" :class="{ active: activeMenu === 'logs' }" @click="switchMenu('logs')"><svg class="icon"><use href="#i-clock" /></svg>修改日志</div>
        <div class="side-nav-item" @click="toast('纠纷仲裁（演示）')"><svg class="icon"><use href="#i-help" /></svg>纠纷仲裁</div>
        <div class="side-nav-item" :class="{ active: activeMenu === 'withdrawals' }" @click="switchMenu('withdrawals')"><svg class="icon"><use href="#i-wallet" /></svg>资金管理</div>
        <div class="side-nav-item" @click="toast('系统配置（演示）')"><svg class="icon"><use href="#i-setting" /></svg>系统配置</div>
      </div>
      <div class="side-foot">
        <div class="side-user"><div class="av">管</div><div><b>平台管理员</b><span>超级管理员</span></div></div>
      </div>
    </aside>

    <main class="main">
      <header class="topbar">
        <div class="crumb">{{ currentMenu.group }} / <b>{{ currentMenu.title }}</b></div>
        <div class="top-actions">
          <button class="icon-btn" type="button" @click="toast('暂无新消息')"><svg class="icon"><use href="#i-bell" /></svg><i class="badge"></i></button>
          <div class="avatar">管</div>
        </div>
      </header>

      <div class="content">
        <template v-if="activeMenu === 'overview'">
        <div class="page-head">
          <div><h1>平台总览</h1><p>今日数据概览 · 2026-11-29</p></div>
          <button class="btn btn-outline" type="button" @click="toast('数据报表（演示）')">导出报表</button>
        </div>

        <div class="stats">
          <div v-for="s in stats" :key="s.label" class="stat">
            <div class="stat-ico" :class="s.tone"><svg class="icon"><use :href="`#${s.icon}`" /></svg></div>
            <div><label>{{ s.label }}</label><b>{{ s.value }}</b><span class="sub" :class="s.up ? 'up' : ''">{{ s.sub }}</span></div>
          </div>
        </div>

        <div class="grid-2">
          <section class="card pad">
            <h3 class="panel-title">近 7 天任务量 <span>单位：单</span></h3>
            <div class="chart">
              <div v-for="(h, i) in chartBars" :key="i" class="bar-col"><i :style="{ height: `${h}%` }"></i></div>
            </div>
            <div class="chart-labels"><span>周一</span><span>周二</span><span>周三</span><span>周四</span><span>周五</span><span>周六</span><span>周日</span></div>
          </section>
          <section class="card pad">
            <h3 class="panel-title">审核待办 <span>点击进入处理</span></h3>
            <div class="todo">
              <div v-for="t in todos" :key="t.title" class="todo-item" @click="toast(`${t.title}（演示）`)">
                <div class="todo-ico"><svg class="icon"><use :href="`#${t.icon}`" /></svg></div>
                <div><b>{{ t.title }}</b><span>{{ t.desc }}</span></div>
                <div class="num">{{ t.num }}</div>
              </div>
            </div>
          </section>
        </div>

        <section class="card pad">
          <h3 class="panel-title">最新商家入驻 <span>共 4 条</span></h3>
          <div class="table-wrap">
            <table>
              <thead><tr><th>企业名称</th><th>联系人 / 电话</th><th>提交时间</th><th>状态</th><th>操作</th></tr></thead>
              <tbody>
                <tr v-for="m in merchants" :key="m.name">
                  <td><b>{{ m.name }}</b></td>
                  <td>{{ m.contact }}</td>
                  <td>{{ m.time }}</td>
                  <td><span class="tag" :class="m.tone">{{ m.status }}</span></td>
                  <td><span class="link" @click="toast('审核详情（演示）')">审核</span></td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
        </template>

        <NoticeAdminView v-else-if="activeMenu === 'notices'" />
        <AuditLogView v-else-if="activeMenu === 'logs'" />
        <TaskReviewView v-else-if="activeMenu === 'tasks'" />
        <WithdrawalAdminView v-else-if="activeMenu === 'withdrawals'" />
      </div>
    </main>
  </div>
</template>

<style scoped>
/* 覆盖全局 .btn 的 width:100%，后台按钮按内容宽度显示 */
.btn { width: auto; flex: none; }
.admin-shell { display: flex; min-height: 100vh; width: 100%; background: var(--bg); }
.sidebar { width: 228px; background: #1F1D35; color: #fff; flex: none; display: flex; flex-direction: column; position: sticky; top: 0; height: 100vh; }
.logo { height: 72px; display: flex; align-items: center; gap: 10px; padding: 0 22px; border-bottom: 1px solid rgba(255,255,255,.08); }
.logo-mark { width: 32px; height: 32px; border-radius: 10px; background: var(--brand); color: #fff; display: flex; align-items: center; justify-content: center; }
.logo b { font-size: 16px; letter-spacing: .5px; }
.logo small { display: block; font-size: 10px; opacity: .45; font-weight: 400; }
.side-nav { flex: 1; padding: 18px 12px; overflow-y: auto; }
.side-nav-label { font-size: 10px; opacity: .4; padding: 0 12px; margin: 14px 0 8px; letter-spacing: 1px; font-weight: 700; }
.side-nav-item { display: flex; align-items: center; gap: 11px; padding: 11px 12px; border-radius: 11px; cursor: pointer; color: rgba(255,255,255,.68); font-size: 13px; font-weight: 600; margin-bottom: 3px; }
.side-nav-item:hover { background: rgba(255,255,255,.06); color: #fff; }
.side-nav-item.active { background: rgba(109,92,231,.22); color: #fff; }
.side-foot { padding: 14px; border-top: 1px solid rgba(255,255,255,.08); }
.side-user { display: flex; align-items: center; gap: 10px; padding: 10px; background: rgba(255,255,255,.06); border-radius: 11px; }
.side-user .av { width: 34px; height: 34px; border-radius: 10px; background: #7C74DC; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 13px; }
.side-user b { font-size: 12px; display: block; }
.side-user span { font-size: 10px; opacity: .55; }

.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.topbar { height: 72px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; justify-content: space-between; padding: 0 28px; position: sticky; top: 0; z-index: 20; }
.crumb { font-size: 13px; color: var(--ink-3); }
.crumb b { color: var(--ink); }
.top-actions { display: flex; align-items: center; gap: 12px; }
.icon-btn { width: 36px; height: 36px; border-radius: 10px; border: 1px solid var(--line); background: #fff; display: flex; align-items: center; justify-content: center; color: var(--ink-2); position: relative; }
.badge { position: absolute; top: 5px; right: 5px; width: 7px; height: 7px; background: var(--accent); border-radius: 50%; border: 1.5px solid #fff; }
.avatar { width: 36px; height: 36px; border-radius: 10px; background: #7C74DC; color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 800; }
.content { padding: 26px 28px 40px; flex: 1; }
.page-head { display: flex; align-items: flex-end; justify-content: space-between; margin-bottom: 20px; }
.page-head h1 { font-size: 22px; font-weight: 800; letter-spacing: -.3px; }
.page-head p { margin: 0; color: var(--ink-3); font-size: 12px; }
.btn { border: 1px solid var(--line); border-radius: 10px; padding: 10px 16px; font-size: 12px; font-weight: 700; background: #fff; color: var(--ink-2); }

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
.chart { width: 100%; height: 220px; display: flex; align-items: flex-end; gap: 16px; padding: 10px 8px 0; }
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
