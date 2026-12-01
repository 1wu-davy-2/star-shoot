<script setup>
/**
 * 全局底部导航（固定在视口底部）：
 * 首页 / 任务 / 消息 / 社区 / 我的。消息 tab 显示未读徽标。
 */
import { onMounted, onUnmounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { chatApi } from '@/api/modules/chat'

const route = useRoute()
const unread = ref(0)
let timer = null

async function refresh() {
  try {
    const d = await chatApi.getUnreadCount()
    unread.value = Number(d?.unread || 0)
  } catch {
    /* 静默：徽标拉取失败不影响导航 */
  }
}

function badgeText(n) {
  return n > 99 ? '99+' : String(n)
}

onMounted(() => {
  refresh()
  timer = setInterval(refresh, 30000)
})
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <nav class="tabbar">
    <router-link to="/m/home" class="tab" :class="{ active: route.path.startsWith('/m/home') || route.path.startsWith('/m/task') }">
      <svg class="icon"><use href="#i-home" /></svg>首页
    </router-link>
    <router-link to="/m/tasks" class="tab" :class="{ active: route.path.startsWith('/m/tasks') }">
      <svg class="icon"><use href="#i-list" /></svg>任务
    </router-link>
    <router-link to="/m/messages" class="tab" :class="{ active: route.path.startsWith('/m/messages') || route.path.startsWith('/m/chat') }">
      <svg class="icon"><use href="#i-chat" /></svg>消息
      <i v-if="unread" class="badge">{{ badgeText(unread) }}</i>
    </router-link>
    <router-link to="/m/community" class="tab" :class="{ active: route.path.startsWith('/m/community') }">
      <svg class="icon"><use href="#i-users" /></svg>社区
    </router-link>
    <router-link to="/m/me" class="tab" :class="{ active: route.path.startsWith('/m/me') || route.path.startsWith('/m/onboarding') || route.path.startsWith('/m/wallet') || route.path.startsWith('/m/level') || route.path.startsWith('/m/settings') || route.path.startsWith('/m/help') }">
      <svg class="icon"><use href="#i-user" /></svg>我的
    </router-link>
  </nav>
</template>

<style scoped>
.tabbar {
  position: fixed;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 100%;
  max-width: 390px;
  height: 62px;
  background: #fff;
  border-top: 1px solid var(--line);
  display: flex;
  z-index: 60;
  padding-bottom: env(safe-area-inset-bottom);
  box-shadow: 0 -2px 12px rgba(26, 29, 41, .05);
}
.tab {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 3px;
  color: var(--ink-3);
  font-size: 10px;
  font-weight: 600;
  text-decoration: none;
  position: relative;
}
.tab.active { color: var(--brand); }
.tab .icon { width: 20px; height: 20px; }
.badge {
  position: absolute;
  top: 0;
  right: calc(50% - 22px);
  min-width: 16px;
  height: 16px;
  background: var(--accent);
  color: #fff;
  font-size: 9px;
  font-weight: 700;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 4px;
  font-style: normal;
  border: 1.5px solid #fff;
}
</style>
