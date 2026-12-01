<script setup>
import TabBar from '@/components/TabBar.vue'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

// TODO: 后端 /levels 就绪后由 store.fetchLevels() 覆盖
const LEVELS = [
  { n: 'Lv1', t: '新人', c: '0-4 单' },
  { n: 'Lv2', t: '试用', c: '5-14 单' },
  { n: 'Lv3', t: '熟练', c: '15-29 单' },
  { n: 'Lv4', t: '骨干', c: '30-49 单' },
  { n: 'Lv5', t: '资深', c: '50-79 单' },
  { n: 'Lv6', t: '金牌', c: '80-119 单' },
  { n: 'Lv7', t: '钻石', c: '120-179 单' },
  { n: 'Lv8', t: '皇冠', c: '180-259 单' },
  { n: 'Lv9', t: '殿堂', c: '260+ 单' },
]

const BENEFITS = [
  { level: 'Lv3 熟练', daily: '8 次', right: '开放中等佣金任务', bonus: '+4%' },
  { level: 'Lv4 骨干', daily: '不限', right: '优先派单', bonus: '+6%' },
  { level: 'Lv5 资深', daily: '不限', right: '专属任务池', bonus: '+8%' },
  { level: 'Lv6 金牌', daily: '不限', right: '高佣邀约', bonus: '+10%' },
]

const current = ref(3)
const completed = ref(28)
const nextThreshold = computed(() => 30)
const progress = computed(() => Math.min(100, Math.round((completed.value / nextThreshold.value) * 100)))

onMounted(() => {
  userStore.fetchLevels().catch(() => {})
})

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}
</script>

<template>
  <div class="page">
    <div class="nav">
      <button class="nav-back" type="button" @click="router.push('/m/me')"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">接单等级</div>
      <button class="nav-act" type="button" @click="toast('等级按累计完成单数自动升级')"><svg class="icon"><use href="#i-help" /></svg></button>
    </div>

    <div class="level-hero">
      <div class="level-card">
        <div class="level-top">
          <div class="level-badge"><b>Lv{{ current }}</b><span>熟练</span></div>
          <div class="level-info">
            <b>熟练达人</b>
            <span>累计完成 {{ completed }} 单 · 佣金加成 +4%</span>
          </div>
        </div>
        <div class="level-prog">
          <div class="row"><span>距离 Lv4 骨干</span><span>{{ completed }} / {{ nextThreshold }} 单</span></div>
          <div class="bar"><i :style="{ width: `${progress}%` }"></i></div>
          <div class="row tip-row"><span class="mini muted">再完成 {{ nextThreshold - completed }} 单即可升级，解锁报名不限次与优先派单</span></div>
        </div>
      </div>
    </div>

    <div class="sec">全部等级 <span class="more">按累计完成单数升级</span></div>
    <div class="level-grid">
      <div
        v-for="lv in LEVELS" :key="lv.n" class="lv"
        :class="{ current: lv.n === `Lv${current}`, done: LEVELS.indexOf(lv) < current - 1 }"
      >
        <div class="n">{{ lv.n }}</div>
        <span class="t">{{ lv.t }}</span>
        <div class="c">{{ lv.c }}</div>
      </div>
    </div>

    <div class="sec">等级权益</div>
    <div class="level-table card pad" style="padding: 0">
      <table>
        <thead><tr><th>等级</th><th>每日报名</th><th>权益</th><th>加成</th></tr></thead>
        <tbody>
          <tr v-for="b in BENEFITS" :key="b.level">
            <td>{{ b.level }}</td><td>{{ b.daily }}</td><td>{{ b.right }}</td><td>{{ b.bonus }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <TabBar />
  </div>
</template>

<style scoped>
.level-hero { background: #fff; padding: 18px 14px; border-bottom: 1px solid var(--line); }
.level-card { background: #F7F5FF; border: 1px solid #E2DCFF; border-radius: 12px; padding: 16px; }
.level-top { display: flex; align-items: center; gap: 13px; }
.level-badge { width: 52px; height: 52px; border-radius: 14px; background: var(--brand); color: #fff; display: flex; flex-direction: column; align-items: center; justify-content: center; flex: none; }
.level-badge b { font-size: 19px; line-height: 1; }
.level-badge span { font-size: 8px; opacity: .85; margin-top: 2px; }
.level-info b { font-size: 17px; font-weight: 800; display: block; }
.level-info span { font-size: 11px; color: var(--ink-2); }
.level-prog { margin-top: 14px; }
.level-prog .row { display: flex; justify-content: space-between; font-size: 10px; color: var(--ink-2); margin-bottom: 6px; }
.level-prog .tip-row { margin: 6px 0 0; }
.level-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; padding: 14px; }
.lv { background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 11px 8px; text-align: center; }
.lv.current { border-color: var(--brand); background: #FAF9FF; }
.lv.done { background: var(--bg); }
.lv .n { font-size: 15px; font-weight: 800; color: var(--brand); }
.lv.done .n { color: var(--ink-3); }
.lv .t { font-size: 10px; color: var(--ink-2); display: block; margin: 3px 0; }
.lv .c { font-size: 9px; color: var(--ink-3); }
.level-table { margin: 0 14px 16px; }
.level-table table { font-size: 11px; width: 100%; border-collapse: collapse; }
.level-table th, .level-table td { padding: 8px 9px; text-align: left; }
.level-table th { background: var(--bg); color: var(--ink-3); font-weight: 700; font-size: 10px; }
.level-table td { border-bottom: 1px solid var(--line-soft); }
</style>
