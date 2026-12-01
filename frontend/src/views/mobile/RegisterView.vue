<script setup>
import { onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import AppInput from '@/components/AppInput.vue'
import AppButton from '@/components/AppButton.vue'

const router = useRouter()
const auth = useAuthStore()

// TODO: 完整注册流程待后端 /auth/register 与短信服务联调
const phone = ref('')
const code = ref('')
const password = ref('')
const agreed = ref(true)
const countdown = ref(0)
let timer = null

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

function sendCode() {
  if (countdown.value > 0 || !phone.value) {
    if (!phone.value) toast('请先填写手机号')
    return
  }
  countdown.value = 60
  // TODO: 对接 POST /auth/sms/send
  toast('验证码已发送（演示）')
  timer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) clearInterval(timer)
  }, 1000)
}

onUnmounted(() => clearInterval(timer))

async function handleRegister() {
  if (!phone.value || !code.value || !password.value) {
    toast('请完整填写注册信息')
    return
  }
  if (!agreed.value) {
    toast('请先同意用户协议与隐私政策')
    return
  }
  try {
    await auth.register({
      phone: phone.value,
      code: code.value,
      password: password.value,
      role: 'talent', // 后端 accounts.User.Role.TALENT
    })
    // 注册接口若未直接下发 token，则用刚设置的密码登录一次，保证后续页面可鉴权
    if (!auth.isAuthenticated) {
      try {
        await auth.login({ phone: phone.value, password: password.value })
      } catch (e) {
        toast('注册成功，请登录后完善资料')
        router.push('/m/login')
        return
      }
    }
    toast('注册成功，请完善资料')
    // 注册后强制引导：先补基本资料，再填收货地址
    router.push('/m/onboarding/basic')
  } catch (e) {
    toast(e?.message || '注册失败，请稍后重试')
  }
}
</script>

<template>
  <div class="page page--plain">
    <div class="auth">
      <div class="auth-logo"><svg class="icon"><use href="#i-camera" /></svg></div>
      <h2>注册账号</h2>
      <p class="sub">手机号注册，实名认证后即可接单</p>

      <AppInput v-model="phone" label="手机号" icon="i-phone" type="tel" placeholder="请输入手机号" />
      <AppInput
        v-model="code" label="验证码" icon="i-shield" placeholder="请输入验证码"
        :suffix="countdown > 0 ? `${countdown}s` : '获取验证码'" :suffix-disabled="countdown > 0"
        @suffix-click="sendCode"
      />
      <AppInput v-model="password" label="设置密码" icon="i-lock" type="password" placeholder="6-20 位密码" />

      <div class="agreement">
        <input id="agreement" v-model="agreed" type="checkbox" />
        <label for="agreement">我已阅读并同意 <b>《用户协议》</b> 和 <b>《隐私政策》</b></label>
      </div>

      <AppButton :loading="auth.loading" @click="handleRegister">注册并实名认证</AppButton>
      <div class="auth-switch">已有账号？<b @click="router.push('/m/login')">返回登录</b></div>
    </div>
  </div>
</template>
