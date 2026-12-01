<script setup>
import { computed } from 'vue'

const props = defineProps({
  variant: { type: String, default: 'primary' }, // primary | accent | line | ghost
  size: { type: String, default: 'md' },        // md | sm
  block: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  type: { type: String, default: 'button' },
})

const emit = defineEmits(['click'])

const variantClass = computed(() => ({
  primary: 'btn-p',
  accent: 'btn-o',
  line: 'btn-line',
  ghost: 'btn-ghost',
}[props.variant] || 'btn-p'))

const classes = computed(() => [
  'btn',
  variantClass.value,
  { 'btn-sm': props.size === 'sm', 'btn-block': props.block },
])
</script>

<template>
  <button
    :type="type"
    :class="classes"
    :disabled="disabled || loading"
    @click="emit('click', $event)"
  >
    <svg v-if="loading" class="icon spin" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3a9 9 0 1 0 9 9" />
    </svg>
    <slot />
  </button>
</template>

<style scoped>
.spin { width: 15px; height: 15px; animation: rotate .8s linear infinite; }
@keyframes rotate { to { transform: rotate(360deg); } }
</style>
