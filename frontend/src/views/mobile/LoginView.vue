<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { defaultHome } from '@/utils/portal'
import AppInput from '@/components/AppInput.vue'
import AppButton from '@/components/AppButton.vue'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

// 演示账号：与 database/seed.sql、docs/README.md 中的测试账号保持一致
const phone = ref('13800138000')
const password = ref('Demo@123456')
const error = ref('')

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

function goRegister() {
  router.push('/m/register')
}

async function handleLogin() {
  error.value = ''
  if (!phone.value || !password.value) {
    error.value = '请填写手机号和密码'
    return
  }
  try {
    await auth.login({ phone: phone.value, password: password.value })
    router.push(route.query.redirect || defaultHome())
  } catch (e) {
    // TODO: 后端 accounts 应用就绪后这里走真实错误提示；联调期给出明确说明。
    error.value = e?.message || '登录失败，请稍后重试'
  }
}

// 演示入口：后端尚未联调时注入本地 token，便于查看需要登录的页面
function demoLogin() {
  auth.useDemoSession()
  router.push(route.query.redirect || defaultHome())
}
</script>

<template>
  <div class="page page--plain">
    <div class="auth">
      <div class="auth-logo"><svg class="icon"><use href="#i-camera" /></svg></div>
      <h2>登录星拍</h2>
      <p class="sub">接单赚钱，从登录开始</p>

      <AppInput v-model="phone" label="手机号" icon="i-phone" type="tel" placeholder="请输入手机号" />
      <AppInput v-model="password" label="密码" icon="i-lock" type="password" placeholder="请输入密码" />

      <p v-if="error" class="form-error">{{ error }}</p>

      <div class="auth-links">
        <span @click="toast('找回密码功能（演示）')">忘记密码？</span>
        <span @click="goRegister">验证码登录</span>
      </div>

      <AppButton :loading="auth.loading" @click="handleLogin">登录</AppButton>

      <div class="auth-switch">还没有账号？<b @click="goRegister">立即注册</b></div>

      <div class="auth-tip">
        <b>安全提示</b><br />
        星拍不会以任何名义收取押金、培训费或信誉分充值费用。任何要求先转账的接单信息均为诈骗。
      </div>

      <button class="demo-btn" type="button" @click="demoLogin">演示账号一键进入</button>
    </div>
  </div>
</template>

<style scoped>
.form-error {
  margin: -6px 0 12px;
  font-size: 11px;
  color: var(--danger);
}
.auth-links span { cursor: pointer; }
.demo-btn {
  width: 100%;
  margin-top: 14px;
  padding: 11px;
  border: 1px dashed var(--line);
  border-radius: 9px;
  background: var(--bg);
  color: var(--ink-3);
  font-size: 11px;
  font-weight: 600;
}
.demo-btn:hover { border-color: var(--brand); color: var(--brand); }
</style>
