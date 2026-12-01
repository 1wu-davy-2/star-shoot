<script setup>
defineProps({
  icon: { type: String, default: 'i-box' },
  title: { type: String, default: '暂无内容' },
  description: { type: String, default: '' },
})
</script>

<template>
  <div class="empty">
    <div class="empty-icon"><svg class="icon"><use :href="`#${icon}`" /></svg></div>
    <p class="empty-title">{{ title }}</p>
    <p v-if="description" class="empty-desc">{{ description }}</p>
    <slot />
  </div>
</template>

<style scoped>
.empty {
  display: flex; flex-direction: column; align-items: center;
  padding: 46px 24px; text-align: center; color: var(--ink-3);
}
.empty-icon {
  width: 56px; height: 56px; border-radius: 16px;
  background: var(--brand-soft); color: var(--brand);
  display: flex; align-items: center; justify-content: center; margin-bottom: 14px;
}
.empty-icon .icon { width: 26px; height: 26px; }
.empty-title { font-size: 14px; font-weight: 700; color: var(--ink-2); }
.empty-desc { font-size: 11px; margin-top: 5px; line-height: 1.7; }
</style>
