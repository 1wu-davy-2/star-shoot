<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { mediaUrl } from '@/api/modules/user'
import { useUserStore } from '@/stores/user'
import AppButton from '@/components/AppButton.vue'

const router = useRouter()
const route = useRoute()
const user = useUserStore()

const MAX_PHOTO_MB = 8

// 与后端 accounts.User.Profile.UserType 枚举保持一致
const USER_TYPES = [
  { value: 'mom', label: '宝妈' },
  { value: 'student', label: '大学生' },
  { value: 'office', label: '白领' },
  { value: 'freelancer', label: '自由职业' },
  { value: 'other', label: '其他' },
]

const form = reactive({
  height_cm: '',
  weight_kg: '',
  age: '',
  age_hidden: false,
  bust_cm: '',
  waist_cm: '',
  hip_cm: '',
  user_type: '',
})

const photos = computed(() => user.photos)
const loading = ref(false)
const uploading = ref(false)
const deletingId = ref(null)
const fileInput = ref(null)
const photosCard = ref(null)

const photoCount = computed(() => user.photoCount)
const minRequired = computed(() => user.photoLimits.min)
const maxAllowed = computed(() => user.photoLimits.max)
const photoShort = computed(() => Math.max(minRequired.value - photoCount.value, 0))
const canNext = computed(() => photoShort.value === 0)

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

function inRange(value, min, max) {
  return Number.isFinite(value) && value >= min && value <= max
}

function num(value) {
  if (value === '' || value === null || value === undefined) return NaN
  return Number(value)
}

/** 返回第一条校验失败提示，全部通过返回空字符串 */
function validate() {
  // 身高/年龄/三围后端为 IntegerField，必须是整数；体重为 DecimalField(1 位小数)
  const height = num(form.height_cm)
  if (!Number.isInteger(height) || !inRange(height, 120, 220)) return '身高请填写 120-220 的整数'
  const weight = num(form.weight_kg)
  if (!inRange(weight, 30, 200)) return '体重请填写 30-200 kg 之间的数值'
  const weightText = String(weight)
  if (weightText.includes('.') && weightText.split('.')[1].length > 1) return '体重最多保留 1 位小数'
  if (!form.age_hidden) {
    const age = num(form.age)
    if (!Number.isInteger(age) || !inRange(age, 18, 70)) return '年龄请填写 18-70 的整数'
  }
  const bust = num(form.bust_cm)
  if (!Number.isInteger(bust) || !inRange(bust, 50, 150)) return '胸围请填写 50-150 的整数'
  const waist = num(form.waist_cm)
  if (!Number.isInteger(waist) || !inRange(waist, 50, 150)) return '腰围请填写 50-150 的整数'
  const hip = num(form.hip_cm)
  if (!Number.isInteger(hip) || !inRange(hip, 50, 150)) return '臀围请填写 50-150 的整数'
  if (!form.user_type) return '请选择你的用户类型'
  return ''
}

async function loadData() {
  try {
    const detail = await user.fetchProfileDetail()
    if (detail) {
      form.height_cm = detail.height_cm ?? ''
      form.weight_kg = detail.weight_kg ?? ''
      form.age = detail.age ?? ''
      form.age_hidden = !!detail.age_hidden
      form.bust_cm = detail.bust_cm ?? ''
      form.waist_cm = detail.waist_cm ?? ''
      form.hip_cm = detail.hip_cm ?? ''
      form.user_type = detail.user_type || ''
    }
  } catch (e) {
    // 后端资料尚未就绪时不阻断填写，保存时会再次提示
  }
  try {
    await user.fetchPhotos()
  } catch (e) {
    // 照片接口未就绪时保持空列表，仍可上传
  }
}

onMounted(async () => {
  await loadData()
  if (route.query.focus === 'photos') {
    await nextTick()
    photosCard.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
})

function pickFile() {
  fileInput.value?.click()
}

function checkFile(file) {
  if (!file.type.startsWith('image/')) return '仅支持上传图片文件'
  if (file.size > MAX_PHOTO_MB * 1024 * 1024) return `单张照片不能超过 ${MAX_PHOTO_MB}MB`
  return ''
}

async function onFilesChange(event) {
  const files = Array.from(event.target.files || [])
  event.target.value = ''
  if (!files.length) return

  const valid = []
  for (const file of files) {
    const msg = checkFile(file)
    if (msg) {
      toast(msg)
      continue
    }
    valid.push(file)
  }
  if (!valid.length) return

  uploading.value = true
  let failed = 0
  let duplicated = 0
  for (const file of valid) {
    try {
      const res = await user.uploadPhoto(file)
      if (res?.duplicated) duplicated += 1
    } catch (e) {
      if (e?.code === 'PHOTO_LIMIT_REACHED' || e?.status === 409) {
        toast(`最多只能上传 ${maxAllowed.value} 张照片`)
        break
      }
      failed += 1
    }
  }
  uploading.value = false
  const messages = []
  if (duplicated) messages.push(`${duplicated} 张已上传过`)
  if (failed) messages.push(`${failed} 张上传失败`)
  if (messages.length) toast(messages.join('，'))
  else if (photoShort.value === 0) toast('照片已达标，可以下一步了')
}

async function removePhoto(photo) {
  if (deletingId.value) return
  deletingId.value = photo.id
  try {
    await user.deletePhoto(photo.id)
  } catch (e) {
    toast(e?.message || '删除失败，请稍后重试')
  } finally {
    deletingId.value = null
  }
}

async function goNext() {
  if (!canNext.value) return
  const msg = validate()
  if (msg) {
    toast(msg)
    return
  }
  loading.value = true
  try {
    const payload = {
      height_cm: num(form.height_cm),
      weight_kg: num(form.weight_kg),
      age_hidden: form.age_hidden,
      bust_cm: num(form.bust_cm),
      waist_cm: num(form.waist_cm),
      hip_cm: num(form.hip_cm),
      user_type: form.user_type,
    }
    // 保密时不传年龄（后端 age_hidden=true 即视为年龄已提供）
    if (!form.age_hidden) payload.age = num(form.age)
    await user.saveProfileDetail(payload)
    router.push({ name: 'onboarding-address' })
  } catch (e) {
    toast(e?.message || '保存失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

/**
 * 放弃修改 / 返回：
 * - 从「我的」进入（from=me）→ 回我的；
 * - 从任务详情「去完善资料」进入（from=task）→ 回该任务详情；
 * - 注册后首次强制完善（无 from）→ 回首页，允许先逛逛再补。
 */
function goBack() {
  if (route.query.from === 'me') {
    router.push('/m/me')
    return
  }
  if (route.query.from === 'task' && route.query.taskId) {
    router.push(`/m/task/${route.query.taskId}`)
    return
  }
  router.push('/m/home')
}
</script>

<template>
  <div class="page page--plain onb">
    <div class="nav">
      <button
        class="nav-back" type="button"
        @click="goBack"
      ><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">完善资料</div>
      <span class="nav-step">1 / 2</span>
    </div>

    <div class="steps">
      <div class="step on">
        <span class="num">1</span>
        <span class="txt"><b>基本资料</b><i>身材数据与照片</i></span>
      </div>
      <svg class="icon line"><use href="#i-right" /></svg>
      <div class="step">
        <span class="num">2</span>
        <span class="txt"><b>收货地址</b><i>接单后寄样</i></span>
      </div>
    </div>

    <div class="sec">身体数据</div>
    <div class="card pad">
      <div class="grid2">
        <div class="metric">
          <label>身高<span class="req-star"> *</span></label>
          <div class="minput">
            <input v-model="form.height_cm" type="number" inputmode="decimal" placeholder="160" />
            <span class="unit">cm</span>
          </div>
        </div>
        <div class="metric">
          <label>体重<span class="req-star"> *</span></label>
          <div class="minput">
            <input v-model="form.weight_kg" type="number" inputmode="decimal" placeholder="50" />
            <span class="unit">kg</span>
          </div>
        </div>
      </div>

      <div class="metric row-between">
        <label>年龄</label>
        <label class="switch">
          <input v-model="form.age_hidden" type="checkbox" />
          <i />
          <span>{{ form.age_hidden ? '已保密' : '保密' }}</span>
        </label>
      </div>
      <div class="minput" :class="{ disabled: form.age_hidden }">
        <input
          v-model="form.age"
          type="number"
          inputmode="numeric"
          :placeholder="form.age_hidden ? '已保密' : '25'"
          :disabled="form.age_hidden"
        />
        <span class="unit">{{ form.age_hidden ? '已保密' : '岁' }}</span>
      </div>
      <p class="hint">开启保密后，年龄不会展示给商家。</p>

      <div class="divider" />

      <div class="grid3">
        <div class="metric">
          <label>胸围<span class="req-star"> *</span></label>
          <div class="minput">
            <input v-model="form.bust_cm" type="number" inputmode="decimal" placeholder="84" />
            <span class="unit">cm</span>
          </div>
        </div>
        <div class="metric">
          <label>腰围<span class="req-star"> *</span></label>
          <div class="minput">
            <input v-model="form.waist_cm" type="number" inputmode="decimal" placeholder="64" />
            <span class="unit">cm</span>
          </div>
        </div>
        <div class="metric">
          <label>臀围<span class="req-star"> *</span></label>
          <div class="minput">
            <input v-model="form.hip_cm" type="number" inputmode="decimal" placeholder="90" />
            <span class="unit">cm</span>
          </div>
        </div>
      </div>
    </div>

    <div class="sec">用户类型</div>
    <div class="card pad">
      <div class="types">
        <button
          v-for="t in USER_TYPES"
          :key="t.value"
          type="button"
          class="type"
          :class="{ on: form.user_type === t.value }"
          @click="form.user_type = t.value"
        >
          <span class="dot" />
          {{ t.label }}
        </button>
      </div>
      <p class="hint">选择后商家可据此匹配更适合的样品。</p>
    </div>

    <div class="sec">
      日常照片
      <span class="more" :class="{ warn: photoShort > 0 }">
        {{ photoShort > 0 ? `还差 ${photoShort} 张` : `已达标 · 最多 ${maxAllowed} 张` }}
      </span>
    </div>
    <div ref="photosCard" class="card pad photos-card">
      <div class="photos">
        <div v-for="p in photos" :key="p.id" class="photo">
          <img :src="mediaUrl(p.url)" :alt="`日常照片 ${p.id}`" />
          <button class="del" type="button" :disabled="deletingId === p.id" @click="removePhoto(p)">
            <svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" /></svg>
          </button>
        </div>
        <button v-if="uploading || photoCount < maxAllowed" class="photo add" type="button" :disabled="uploading" @click="pickFile">
          <svg class="icon"><use :href="uploading ? '#i-clock' : '#i-plus'" /></svg>
          <span>{{ uploading ? '上传中' : '上传照片' }}</span>
        </button>
      </div>
      <input
        ref="fileInput"
        class="file"
        type="file"
        accept="image/*"
        multiple
        @change="onFilesChange"
      />
      <p class="hint">
        已上传 {{ photoCount }}/{{ minRequired }} 张，单张不超过 {{ MAX_PHOTO_MB }}MB；照片仅用于商家匹配，不公开展示。
      </p>
    </div>

    <div class="footer">
      <p v-if="photoShort > 0" class="need">还需上传 {{ photoShort }} 张照片</p>
      <AppButton :loading="loading" :disabled="!canNext" @click="goNext">
        下一步 · 填写收货地址
      </AppButton>
    </div>
  </div>
</template>

<style scoped>
.nav-back { width: 32px; height: 32px; border: none; background: transparent; display: flex; align-items: center; justify-content: center; cursor: pointer; color: var(--ink-2); border-radius: 8px; margin-left: -6px; }
.onb { padding-bottom: 104px; }
.nav-step { font-size: 11px; color: var(--ink-3); font-weight: 600; }

.steps { display: flex; align-items: center; gap: 8px; padding: 12px 14px; background: #fff; border-bottom: 1px solid var(--line); }
.step { display: flex; align-items: center; gap: 8px; flex: 1; min-width: 0; }
.step .num {
  width: 22px; height: 22px; border-radius: 50%; flex: none;
  display: flex; align-items: center; justify-content: center;
  background: #F2F3F6; color: var(--ink-3); font-size: 11px; font-weight: 700;
}
.step.on .num { background: var(--brand); color: #fff; }
.step .txt { display: flex; flex-direction: column; min-width: 0; }
.step .txt b { font-size: 12px; font-weight: 700; color: var(--ink-3); }
.step .txt i { font-style: normal; font-size: 10px; color: var(--ink-3); }
.step.on .txt b { color: var(--ink); }
.steps .line { width: 14px; height: 14px; color: var(--line); }

/* 用 minmax(0, 1fr) 而不是 1fr：1fr 的隐含最小值是 auto，
   会被 input 的固有宽度撑开导致列宽溢出容器（窄屏尤其明显）。 */
.grid2 { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 10px; }
.grid3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.metric { min-width: 0; }
.metric label { display: block; font-size: 11px; font-weight: 700; color: var(--ink-2); margin-bottom: 6px; }
.req-star { color: var(--danger); }
.minput {
  height: 40px; border: 1px solid var(--line); border-radius: var(--r-xs);
  display: flex; align-items: center; padding: 0 10px; background: #fff;
  transition: border-color .15s, box-shadow .15s;
}
.minput:focus-within { border-color: var(--brand); box-shadow: 0 0 0 3px var(--brand-soft); }
.minput.disabled { background: var(--bg); }
.minput input {
  border: none; outline: none; background: transparent; flex: 1; min-width: 0;
  font-size: 14px; font-weight: 600; color: var(--ink);
}
.minput input::placeholder { color: #B4BAC7; font-weight: 400; }
.minput .unit { font-size: 10px; color: var(--ink-3); flex: none; margin-left: 4px; }

.row-between { display: flex; align-items: center; justify-content: space-between; margin: 14px 0 6px; }
.row-between label { margin-bottom: 0; }

.switch { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; flex: none; }
.switch input { position: absolute; opacity: 0; width: 0; height: 0; }
.switch i {
  width: 32px; height: 18px; border-radius: 9px; background: #D8DCE6;
  position: relative; transition: background .18s; flex: none;
}
.switch i::after {
  content: ''; position: absolute; top: 2px; left: 2px;
  width: 14px; height: 14px; border-radius: 50%; background: #fff;
  transition: transform .18s; box-shadow: 0 1px 2px rgba(26,29,41,.12);
}
.switch input:checked + i { background: var(--brand); }
.switch input:checked + i::after { transform: translateX(14px); }
/* nowrap：避免父容器宽度紧张时「保密」被拆成竖排单字 */
.switch span { font-size: 10px; color: var(--ink-3); font-weight: 600; white-space: nowrap; }
.switch input:checked ~ span { color: var(--brand); }

.divider { height: 1px; background: var(--line-soft); margin: 16px 0; }

.hint { font-size: 10px; color: var(--ink-3); line-height: 1.7; margin-top: 8px; }

.types { display: flex; flex-wrap: wrap; gap: 8px; }
.type {
  flex: 1 1 calc(33.333% - 8px); min-width: 88px;
  height: 38px; border: 1px solid var(--line); border-radius: var(--r-xs);
  background: #fff; font-size: 12px; font-weight: 600; color: var(--ink-2);
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  transition: border-color .15s, background .15s, color .15s;
}
.type .dot { width: 5px; height: 5px; border-radius: 50%; background: var(--line); }
.type.on { border-color: var(--brand); background: var(--brand-soft); color: var(--brand); }
.type.on .dot { background: var(--brand); }

.photos { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.more.warn { color: var(--warn); }
.photos-card { scroll-margin-top: 62px; }
.photo {
  position: relative; aspect-ratio: 1 / 1; border-radius: var(--r-xs);
  overflow: hidden; background: var(--bg); border: 1px solid var(--line-soft);
}
.photo img { width: 100%; height: 100%; object-fit: cover; }
.photo .del {
  position: absolute; top: 3px; right: 3px; width: 20px; height: 20px;
  border: none; border-radius: 50%; background: rgba(26,29,41,.62); padding: 0;
  display: flex; align-items: center; justify-content: center;
}
.photo .del svg { width: 11px; height: 11px; stroke: #fff; stroke-width: 2.2; fill: none; stroke-linecap: round; }
.photo.add {
  border: 1px dashed var(--line); background: #fff; color: var(--ink-3);
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
  font-size: 10px; font-weight: 600;
}
.photo.add .icon { width: 18px; height: 18px; }
.photo.add:disabled { opacity: .6; }
.file { display: none; }

.footer {
  position: fixed; bottom: 0; left: 50%; transform: translateX(-50%);
  width: 100%; max-width: 390px; padding: 10px 14px 14px;
  background: #fff; border-top: 1px solid var(--line); z-index: 20;
}
.footer .need { font-size: 10px; color: var(--warn); text-align: center; margin-bottom: 7px; }
</style>
