<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const toast = (m) => window.dispatchEvent(new CustomEvent('app:toast', { detail: m }))

const notifyOrder = ref(true)
const notifyCommunity = ref(true)
const notifyMarketing = ref(false)

function clearCache() {
  try {
    // 仅清页面缓存相关，保留登录态
    sessionStorage.clear()
    toast('缓存已清理')
  } catch (e) {
    toast('清理失败，请重试')
  }
}

function about() {
  toast('星拍 StarPick v1.0 · 演示版')
}

function back() {
  router.push('/m/me')
}
</script>

<template>
  <div class="page page--plain">
    <div class="nav">
      <button class="nav-back" type="button" @click="back"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">设置</div>
    </div>

    <div class="sec-title">消息通知</div>
    <div class="menu">
      <div class="switch-row">
        <div><b>任务通知</b><span>报名结果、发货与审核提醒</span></div>
        <button class="switch" :class="{ on: notifyOrder }" type="button" @click="notifyOrder = !notifyOrder"><i /></button>
      </div>
      <div class="switch-row">
        <div><b>社区互动</b><span>帖子被点赞、评论与回复</span></div>
        <button class="switch" :class="{ on: notifyCommunity }" type="button" @click="notifyCommunity = !notifyCommunity"><i /></button>
      </div>
      <div class="switch-row">
        <div><b>活动推广</b><span>平台活动与优惠信息</span></div>
        <button class="switch" :class="{ on: notifyMarketing }" type="button" @click="notifyMarketing = !notifyMarketing"><i /></button>
      </div>
    </div>

    <div class="sec-title">通用</div>
    <div class="menu">
      <div class="cell" @click="clearCache"><span>清理页面缓存</span><svg class="icon"><use href="#i-right" /></svg></div>
      <div class="cell" @click="about"><span>关于星拍</span><svg class="icon"><use href="#i-right" /></svg></div>
    </div>

    <p class="tip">修改通知设置后即时生效；清理缓存不会退出登录，也不会影响任务数据。</p>
  </div>
</template>

<style scoped>
.nav { height: 50px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; padding: 0 14px; gap: 10px; position: sticky; top: 0; z-index: 15; }
.nav-back { width: 32px; height: 32px; border: none; background: transparent; display: flex; align-items: center; justify-content: center; cursor: pointer; color: var(--ink-2); border-radius: 8px; }
.nav-title { font-size: 15px; font-weight: 700; }
.sec-title { font-size: 12px; font-weight: 700; color: var(--ink-3); padding: 18px 16px 8px; }
.menu { background: #fff; border: 1px solid var(--line); border-radius: 12px; margin: 0 14px; overflow: hidden; }
.switch-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 13px 14px; border-bottom: 1px solid var(--line); }
.switch-row:last-child { border-bottom: none; }
.switch-row b { font-size: 13px; display: block; }
.switch-row span { font-size: 10px; color: var(--ink-3); }
.switch { width: 42px; height: 24px; border-radius: 13px; background: #D9DCE6; border: none; position: relative; cursor: pointer; transition: background .2s; flex: none; }
.switch i { position: absolute; top: 2px; left: 2px; width: 20px; height: 20px; border-radius: 50%; background: #fff; transition: left .2s; box-shadow: 0 1px 3px rgba(0,0,0,.18); font-style: normal; }
.switch.on { background: var(--brand); }
.switch.on i { left: 20px; }
.cell { display: flex; align-items: center; justify-content: space-between; padding: 13px 14px; font-size: 13px; font-weight: 600; cursor: pointer; border-bottom: 1px solid var(--line); }
.cell:last-child { border-bottom: none; }
.cell .icon { width: 14px; height: 14px; color: var(--ink-3); }
.tip { font-size: 10px; color: var(--ink-3); line-height: 1.7; padding: 14px 16px 30px; margin: 0; }
</style>
