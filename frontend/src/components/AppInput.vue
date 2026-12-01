<script setup>
defineProps({
  modelValue: { type: [String, Number], default: '' },
  label: { type: String, default: '' },
  icon: { type: String, default: '' }, // 图标 symbol id，如 i-phone
  type: { type: String, default: 'text' },
  placeholder: { type: String, default: '' },
  suffix: { type: String, default: '' }, // 右侧操作文字，如「获取验证码」
  suffixDisabled: { type: Boolean, default: false },
  required: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'suffix-click'])
</script>

<template>
  <div class="field">
    <label v-if="label">
      {{ label }}<span v-if="required" class="req-star"> *</span>
    </label>
    <div class="input">
      <svg v-if="icon" class="icon"><use :href="`#${icon}`" /></svg>
      <input
        :type="type"
        :value="modelValue"
        :placeholder="placeholder"
        @input="emit('update:modelValue', $event.target.value)"
      />
      <button
        v-if="suffix"
        class="code"
        type="button"
        :disabled="suffixDisabled"
        @click="emit('suffix-click')"
      >{{ suffix }}</button>
    </div>
  </div>
</template>
