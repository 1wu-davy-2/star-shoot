<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import AppInput from '@/components/AppInput.vue'
import AppButton from '@/components/AppButton.vue'

const router = useRouter()
const route = useRoute()
const user = useUserStore()

const form = reactive({
  receiver_name: '',
  phone: '',
  province: '',
  city: '',
  district: '',
  detail: '',
})

const loading = ref(false)

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

onMounted(async () => {
  try {
    const data = await user.fetchAddress()
    if (data) {
      form.receiver_name = data.receiver_name || ''
      form.phone = data.phone || ''
      form.province = data.province || ''
      form.city = data.city || ''
      form.district = data.district || ''
      form.detail = data.detail || ''
    }
  } catch (e) {
    // 后端地址接口未就绪时允许手动填写
  }
})

function validate() {
  if (!form.receiver_name.trim()) return '请填写收货人姓名'
  if (!/^1\d{10}$/.test(form.phone.trim())) return '请填写正确的 11 位手机号'
  if (!form.province.trim() || !form.city.trim() || !form.district.trim()) return '请完整填写省 / 市 / 区'
  if (form.detail.trim().length < 5) return '详细地址不少于 5 个字'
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
    await user.saveAddress({
      receiver_name: form.receiver_name.trim(),
      phone: form.phone.trim(),
      province: form.province.trim(),
      city: form.city.trim(),
      district: form.district.trim(),
      detail: form.detail.trim(),
    })
    if (route.query.from === 'me') {
      router.push('/m/me')
      toast('收货地址已保存')
    } else if (route.query.from === 'task' && route.query.taskId) {
      router.push(`/m/task/${route.query.taskId}`)
      toast('收货地址已保存，可以继续报名了')
    } else {
      router.push('/m/home')
      toast('资料已完成，可以开始接单啦')
    }
  } catch (e) {
    toast(e?.message || '地址保存失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

/** 返回去向：我的 / 任务详情 / 引导上一步 */
function goBack() {
  if (route.query.from === 'me') {
    router.push('/m/me')
    return
  }
  if (route.query.from === 'task' && route.query.taskId) {
    router.push(`/m/task/${route.query.taskId}`)
    return
  }
  router.push({ name: 'onboarding-basic' })
}
</script>

<template>
  <div class="page page--plain onb">
    <div class="nav">
      <button class="nav-back" type="button" @click="goBack"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">收货地址</div>
      <span class="nav-step">2 / 2</span>
    </div>

    <div class="steps">
      <div class="step done">
        <span class="num"><svg class="icon"><use href="#i-check" /></svg></span>
        <span class="txt"><b>基本资料</b><i>已完成</i></span>
      </div>
      <svg class="icon line"><use href="#i-right" /></svg>
      <div class="step on">
        <span class="num">2</span>
        <span class="txt"><b>收货地址</b><i>接单后寄样</i></span>
      </div>
    </div>

    <div class="sec">收货信息</div>
    <div class="card pad">
      <AppInput v-model="form.receiver_name" label="收货人" icon="i-user" placeholder="请输入真实姓名" required />
      <AppInput v-model="form.phone" label="手机号" icon="i-phone" type="tel" placeholder="用于接收快递通知" required />

      <div class="field">
        <label>所在地区<span class="req-star"> *</span></label>
        <div class="region">
          <input v-model="form.province" type="text" placeholder="省" />
          <input v-model="form.city" type="text" placeholder="市" />
          <input v-model="form.district" type="text" placeholder="区 / 县" />
        </div>
      </div>

      <div class="field">
        <label>详细地址<span class="req-star"> *</span></label>
        <div class="textarea">
          <textarea v-model="form.detail" rows="3" placeholder="街道、门牌号、楼栋单元等，方便快递准确送达" />
        </div>
      </div>

      <p class="hint">地址仅用于商家寄送样品，不会在社区公开展示。接单后请保持收件畅通。</p>
    </div>

    <div class="footer">
      <button class="btn btn-line back" type="button" @click="goBack">上一步</button>
      <AppButton :loading="loading" class="finish" @click="submit">完成</AppButton>
    </div>
  </div>
</template>

<style scoped>
.onb { padding-bottom: 96px; }
.nav-step { font-size: 11px; color: var(--ink-3); font-weight: 600; }

.steps { display: flex; align-items: center; gap: 8px; padding: 12px 14px; background: #fff; border-bottom: 1px solid var(--line); }
.step { display: flex; align-items: center; gap: 8px; flex: 1; min-width: 0; }
.step .num {
  width: 22px; height: 22px; border-radius: 50%; flex: none;
  display: flex; align-items: center; justify-content: center;
  background: #F2F3F6; color: var(--ink-3); font-size: 11px; font-weight: 700;
}
.step .num .icon { width: 12px; height: 12px; }
.step.on .num { background: var(--brand); color: #fff; }
.step.done .num { background: var(--success-soft); color: var(--success); }
.step .txt { display: flex; flex-direction: column; min-width: 0; }
.step .txt b { font-size: 12px; font-weight: 700; color: var(--ink-3); }
.step .txt i { font-style: normal; font-size: 10px; color: var(--ink-3); }
.step.on .txt b, .step.done .txt b { color: var(--ink); }
.steps .line { width: 14px; height: 14px; color: var(--line); }

.region { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.region input {
  height: 44px; border: 1px solid var(--line); border-radius: 9px;
  padding: 0 10px; outline: none; font-size: 13px; background: #fff; min-width: 0;
  transition: border-color .15s, box-shadow .15s;
}
.region input:focus { border-color: var(--brand); box-shadow: 0 0 0 3px var(--brand-soft); }
.region input::placeholder { color: #B4BAC7; }
.textarea { border: 1px solid var(--line); border-radius: 9px; padding: 10px 12px; background: #fff; transition: border-color .15s, box-shadow .15s; }
.textarea:focus-within { border-color: var(--brand); box-shadow: 0 0 0 3px var(--brand-soft); }
.textarea textarea { border: none; outline: none; width: 100%; resize: none; background: transparent; font-size: 13px; line-height: 1.6; }
.textarea textarea::placeholder { color: #B4BAC7; }
.hint { font-size: 10px; color: var(--ink-3); line-height: 1.7; }

.footer {
  position: fixed; bottom: 0; left: 50%; transform: translateX(-50%);
  width: 100%; max-width: 390px; padding: 10px 14px 14px;
  background: #fff; border-top: 1px solid var(--line); z-index: 20;
  display: flex; gap: 10px;
}
.footer .back { flex: 0 0 96px; width: 96px; }
.footer .finish { flex: 1; }
</style>
