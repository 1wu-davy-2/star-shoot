<script setup>
import { onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { authApi } from '@/api/modules/auth'
import AppInput from '@/components/AppInput.vue'
import AppButton from '@/components/AppButton.vue'

const router = useRouter()
const auth = useAuthStore()

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/
const PHONE_RE = /^1[3-9]\d{9}$/

const phone = ref('')
const email = ref('')
const code = ref('')
const password = ref('')
const agreed = ref(true)
const countdown = ref(0)
const sending = ref(false)
let timer = null

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

function startCountdown() {
  countdown.value = 60
  clearInterval(timer)
  timer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) clearInterval(timer)
  }, 1000)
}

async function sendCode() {
  if (countdown.value > 0 || sending.value) return
  if (!phone.value) {
    toast('请先填写手机号')
    return
  }
  if (!PHONE_RE.test(phone.value)) {
    toast('手机号格式不正确')
    return
  }
  if (!email.value) {
    toast('请先填写邮箱')
    return
  }
  if (!EMAIL_RE.test(email.value)) {
    toast('邮箱格式不正确')
    return
  }
  sending.value = true
  try {
    const data = await authApi.sendEmailCode(email.value)
    // DEBUG 环境后端会回传验证码，便于本地联调；生产环境无此字段。
    if (data && data.code) {
      toast(`验证码已发送到邮箱（演示验证码 ${data.code}）`)
    } else {
      toast('验证码已发送到你的邮箱')
    }
    startCountdown()
  } catch (e) {
    toast(e?.message || '验证码发送失败，请稍后重试')
  } finally {
    sending.value = false
  }
}

onUnmounted(() => clearInterval(timer))

async function handleRegister() {
  if (!phone.value || !email.value || !code.value || !password.value) {
    toast('请完整填写注册信息')
    return
  }
  if (!PHONE_RE.test(phone.value)) {
    toast('手机号格式不正确')
    return
  }
  if (!EMAIL_RE.test(email.value)) {
    toast('邮箱格式不正确')
    return
  }
  if (!agreed.value) {
    toast('请先同意用户协议与隐私政策')
    return
  }
  try {
    await auth.register({
      phone: phone.value,
      email: email.value,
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
      <p class="sub">手机号注册，验证码发送至邮箱，实名认证后即可接单</p>

      <AppInput v-model="phone" label="手机号" icon="i-phone" type="tel" placeholder="请输入手机号" />
      <AppInput v-model="email" label="邮箱" icon="i-mail" type="email" placeholder="请输入邮箱" />
      <AppInput
        v-model="code" label="验证码" icon="i-shield" placeholder="请输入邮箱验证码"
        :suffix="countdown > 0 ? `${countdown}s` : '获取验证码'" :suffix-disabled="countdown > 0"
        @suffix-click="sendCode"
      />
      <p class="code-hint">验证码将发送到你的邮箱，请先填写手机号与邮箱后点击「获取验证码」</p>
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
