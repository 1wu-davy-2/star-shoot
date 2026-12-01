<script setup>
import { computed } from 'vue'
import { ORDER_STATUS_LABELS, TASK_STATUS_LABELS } from '@/constants/enums'

const props = defineProps({
  value: { type: String, default: '' }, // 后端英文枚举值，优先使用
  text: { type: String, default: '' },  // 直接展示的文案
  tone: { type: String, default: '' },  // b | o | g | gray | y | r
})

// 英文枚举值统一转成中文展示
const displayText = computed(() => props.text || ORDER_STATUS_LABELS[props.value] || TASK_STATUS_LABELS[props.value] || props.value)

const autoTone = computed(() => {
  const map = {
    pending_review: 'o', submitted: 'o', pending: 'o',
    applied: 'b', selected: 'b', shipping: 'b',
    completed: 'g', approved: 'g', paid: 'g', recruiting: 'g',
    returning: 'gray', shipped: 'gray', closed: 'gray',
    rejected: 'r', banned: 'r',
    待审核: 'o', 审核中: 'o', 急招: 'o',
    已完成: 'g', 已通过: 'g', 已到账: 'g',
    待寄回: 'gray', 草稿: 'gray',
    待拍摄: 'b', 报名成功: 'b',
    违规: 'r', 已拒绝: 'r',
  }
  return map[props.value] || map[props.text] || 'gray'
})

const finalTone = computed(() => props.tone || autoTone.value)
</script>

<template>
  <span class="tag" :class="finalTone"><slot>{{ displayText }}</slot></span>
</template>
