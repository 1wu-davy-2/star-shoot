<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import AppInput from '@/components/AppInput.vue'
import AppButton from '@/components/AppButton.vue'

const router = useRouter()
const user = useUserStore()
// 支付宝实名：仅收集真实姓名、支付宝账号、手机号（不再收集身份证号）
const realName = ref('')
const alipayAccount = ref('')
const phone = ref('')
const loading = ref(false)
const pendingTip = ref(false)

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

onMounted(async () => {
  const status = await user.fetchAlipay()
  if (status === 'verified' || user.profile?.alipay_verified) {
    toast('已完成支付宝实名认证')
    router.replace('/m/me')
    return
  }
  // pending 时允许重新提交修正信息，仅做提示
  pendingTip.value = status === 'pending'
})

function validate() {
  if (realName.value.trim().length < 2) return '请填写支付宝真实姓名'
  const account = alipayAccount.value.trim()
  if (!/^1\d{10}$/.test(account) && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(account)) {
    return '支付宝账号请填写手机号或邮箱'
  }
  // 手机号为选填，填了才校验格式
  if (phone.value.trim() && !/^1\d{10}$/.test(phone.value.trim())) return '请填写正确的 11 位手机号'
  return ''
}

async function submit() {
  const msg = validate()
  if (msg) {
    toast(msg)
    return
  }
  loading.value = true
  try {
    const res = await user.updateAlipay({
      real_name: realName.value.trim(),
      alipay_account: alipayAccount.value.trim(),
      phone: phone.value.trim(),
    })
    if (res?.status === 'verified') toast('实名认证已通过')
    else toast('实名信息已提交，审核中')
    router.push('/m/me')
  } catch (e) {
    if (e?.code === 'ALIPAY_ALREADY_VERIFIED' || e?.status === 409) {
      toast('已完成实名认证，无需重复提交')
      router.push('/m/me')
      return
    }
    toast(e?.message || '提交失败，请稍后重试')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="page page--plain">
    <div class="nav">
      <button class="nav-back" type="button" @click="router.back()"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">支付宝实名认证</div>
    </div>
    <div class="auth" style="padding-top: 22px">
      <p class="sub">佣金将通过支付宝提现，请填写与支付宝一致的实名信息。提交后不可随意修改。</p>

      <div v-if="pendingTip" class="auth-tip" style="margin: 0 0 16px">
        <b>审核中</b><br />
        上一次提交的实名信息正在审核，如需修改可直接重新提交。
      </div>

      <AppInput v-model="realName" label="支付宝真实姓名" icon="i-user" placeholder="请输入支付宝绑定的真实姓名" required />
      <AppInput v-model="alipayAccount" label="支付宝账号" icon="i-wallet" placeholder="手机号或邮箱" required />
      <AppInput v-model="phone" label="手机号（选填）" icon="i-phone" type="tel" placeholder="支付宝绑定手机号，用于接收提现通知" />

      <AppButton :loading="loading" @click="submit">提交实名信息</AppButton>

      <div class="auth-tip">
        <b>信息用途</b><br />
        真实姓名与支付宝账号仅用于佣金提现打款，加密存储，不会公开展示。平台不会索要支付宝登录密码、支付密码或短信验证码，也无需提供任何证件照片。
      </div>
    </div>
  </div>
</template>
