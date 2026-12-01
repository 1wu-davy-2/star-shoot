<script setup>
/**
 * 我的任务 · 订单详情（不是商品详情）
 * 展示订单流程、商家拍摄要求（参考图 + 外部平台链接）、
 * 成片上传（图片/视频，按 min_photos / require_video 校验）与寄回单号。
 */
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusTag from '@/components/StatusTag.vue'
import AppButton from '@/components/AppButton.vue'
import { tasksApi } from '@/api/modules/tasks'
import { ORDER_STATUS_LABELS, labelOf, TASK_CATEGORY_LABELS } from '@/constants/enums'

const route = useRoute()
const router = useRouter()
const orderId = route.params.id

const order = ref(null)
const loading = ref(true)
const uploading = ref(false)
const submitting = ref(false)
const returning = ref(false)
const returnNo = ref('')
const preview = ref(null)
const lightbox = ref(null)

const STEPS = [
  { key: 'applied', label: '报名' },
  { key: 'shipped', label: '收货' },
  { key: 'shooting', label: '拍摄' },
  { key: 'submitted', label: '审核' },
  { key: 'completed', label: '完成' },
]
const STATUS_ORDER = {
  applied: 1, selected: 2, shipped: 2, shooting: 3,
  submitted: 4, returning: 4, completed: 5,
}

const statusLabel = computed(() => labelOf(ORDER_STATUS_LABELS, order.value?.status))
const currentStep = computed(() => STATUS_ORDER[order.value?.status] || 1)
const task = computed(() => order.value?.task || {})
const requirement = computed(() => task.value.requirement || '请按商家要求完成拍摄')
const minPhotos = computed(() => Number(task.value.min_photos || 3))
const requireVideo = computed(() => Boolean(task.value.require_video))
const referenceImages = computed(() => task.value.reference_images || [])
const referenceLinks = computed(() => task.value.reference_links || [])
const photos = computed(() => (order.value?.submitted_images || []).filter((x) => x?.type !== 'video'))
const videos = computed(() => (order.value?.submitted_images || []).filter((x) => x?.type === 'video'))
const photoReady = computed(() => photos.value.length >= minPhotos.value)
const videoReady = computed(() => !requireVideo.value || videos.value.length > 0)

function toast(m) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: m }))
}

async function fetchDetail() {
  loading.value = true
  try {
    const d = await tasksApi.getOrderDetail(orderId)
    order.value = d?.data || d
  } catch (e) {
    toast(e?.message || '订单详情加载失败')
  } finally {
    loading.value = false
  }
}

async function startShooting() {
  try {
    await tasksApi.startShooting(orderId)
    toast('已进入拍摄阶段')
    await fetchDetail()
  } catch (e) {
    toast(e?.message || '操作失败')
  }
}

async function onPickFiles(event) {
  const files = Array.from(event.target.files || [])
  event.target.value = ''
  if (!files.length) return
  uploading.value = true
  let ok = 0
  for (const file of files) {
    try {
      const d = await tasksApi.uploadAsset(file, 'submission')
      const asset = d?.data || d
      const list = [...(order.value.submitted_images || []), {
        id: asset.id, url: asset.url, type: asset.type, mime: asset.mime,
      }]
      // 乐观更新；提交时后端会按 min_photos / require_video 复核
      order.value.submitted_images = list
      ok += 1
    } catch (e) {
      toast(`${file.name}：${e?.message || '上传失败'}`)
    }
  }
  uploading.value = false
  if (ok) toast(`已上传 ${ok} 个文件，记得点「提交成片」`)
}

function removeAsset(index) {
  const list = [...(order.value.submitted_images || [])]
  list.splice(index, 1)
  order.value.submitted_images = list
}

async function submit() {
  if (!photoReady.value) {
    toast(`还需上传 ${Math.max(0, minPhotos.value - photos.value.length)} 张图片`)
    return
  }
  if (!videoReady.value) {
    toast('该任务要求上传视频，请补充视频文件')
    return
  }
  submitting.value = true
  try {
    const d = await tasksApi.submitOrder(orderId, {
      images: order.value.submitted_images,
      note: '达人提交成片',
    })
    order.value = d?.data || d
    toast('成片已提交，等待商家审核')
  } catch (e) {
    toast(e?.message || '提交失败')
  } finally {
    submitting.value = false
  }
}

async function doReturn() {
  if (!returnNo.value.trim()) { toast('请填写寄回单号'); return }
  returning.value = true
  try {
    const d = await tasksApi.returnOrder(orderId, { return_no: returnNo.value.trim() })
    order.value = d?.data || d
    toast('已记录寄回单号')
  } catch (e) {
    toast(e?.message || '提交失败')
  } finally {
    returning.value = false
  }
}

async function copyLink(url) {
  try {
    await navigator.clipboard.writeText(url)
    toast('链接已复制，可粘贴到对应平台查看')
  } catch {
    toast(`复制失败，请手动复制：${url}`)
  }
}

function fmt(dt) {
  if (!dt) return '—'
  const d = new Date(dt)
  if (Number.isNaN(d.getTime())) return String(dt)
  return `${d.getMonth() + 1}-${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

onMounted(fetchDetail)
</script>

<template>
  <div class="page page--plain">
    <div class="nav">
      <button class="nav-back" type="button" @click="router.push('/m/tasks')">
        <svg class="icon"><use href="#i-back" /></svg>
      </button>
      <div class="nav-title">任务详情</div>
      <StatusTag v-if="order" :value="order.status" />
    </div>

    <div v-if="loading" class="state">加载中…</div>
    <template v-else-if="order">
      <!-- 任务概要（非商品详情） -->
      <section class="hero">
        <div class="hero-top">
          <div class="thumb">
            <img v-if="task.cover_url" :src="task.cover_url" :alt="task.title" />
            <svg v-else class="icon"><use href="#i-camera" /></svg>
          </div>
          <div class="hero-info">
            <h2>{{ task.title }}</h2>
            <div class="tags">
              <span class="tag">{{ labelOf(TASK_CATEGORY_LABELS, task.category, task.category) }}</span>
              <span class="tag g">{{ task.type_label || (task.type === 'gift' ? '赠拍' : '寄拍') }}</span>
            </div>
            <div class="commission"><small>佣金</small><b>¥{{ task.commission }}</b></div>
          </div>
        </div>
      </section>

      <!-- 流程进度 -->
      <section class="card steps-card">
        <div class="sec-title">订单进度</div>
        <div class="steps">
          <div v-for="(s, i) in STEPS" :key="s.key" class="step"
            :class="{ done: i + 1 < currentStep, now: i + 1 === currentStep }">
            <i>{{ i + 1 < currentStep ? '✓' : i + 1 }}</i>
            <em>{{ s.label }}</em>
          </div>
        </div>
      </section>

      <!-- 物流信息 -->
      <section v-if="order.ship_no" class="card">
        <div class="sec-title">样品物流</div>
        <div class="kv"><span>快递公司</span><b>{{ order.ship_company || '—' }}</b></div>
        <div class="kv"><span>发货单号</span><b>{{ order.ship_no }}</b></div>
      </section>

      <!-- 拍摄要求 -->
      <section class="card">
        <div class="sec-title">拍摄要求</div>
        <p class="requirement">{{ requirement }}</p>
        <div class="rule-row">
          <span>最少返图 <b>{{ minPhotos }}</b> 张</span>
          <span :class="{ need: requireVideo }">{{ requireVideo ? '需要视频 ✓' : '不要求视频' }}</span>
        </div>

        <!-- 参考样式图 -->
        <div v-if="referenceImages.length" class="ref-block">
          <div class="sub-title">商家参考样式（点击放大）</div>
          <div class="ref-grid">
            <img v-for="(img, i) in referenceImages" :key="i" :src="img.url || img"
              :alt="`参考图 ${i + 1}`" loading="lazy" @click="lightbox = img.url || img" />
          </div>
        </div>

        <!-- 外部平台链接 -->
        <div v-if="referenceLinks.length" class="ref-block">
          <div class="sub-title">参考链接（跳转 / 复制）</div>
          <div v-for="(link, i) in referenceLinks" :key="i" class="link-row">
            <a :href="link.url" target="_blank" rel="noopener noreferrer">
              <svg class="icon"><use href="#i-right" /></svg>{{ link.platform }}
            </a>
            <button type="button" @click="copyLink(link.url)">复制链接</button>
          </div>
        </div>
      </section>

      <!-- 我的成片 -->
      <section class="card">
        <div class="sec-title">
          我的成片
          <span class="counter" :class="{ ok: photoReady }">{{ photos.length }}/{{ minPhotos }} 张</span>
          <span v-if="requireVideo" class="counter" :class="{ ok: videoReady }">视频 {{ videos.length }} 个</span>
        </div>

        <template v-if="order.status === 'shipped' || order.status === 'selected'">
          <button class="start-btn" type="button" @click="startShooting">开始拍摄</button>
        </template>

        <template v-if="order.status === 'shooting' || order.submitted_images?.length">
          <label class="upload">
            <input type="file" accept="image/*,video/mp4,video/quicktime,video/webm" multiple
              :disabled="uploading" @change="onPickFiles" />
            <svg class="icon"><use href="#i-camera" /></svg>
            {{ uploading ? '上传中…' : '上传测评图 / 视频' }}
          </label>
          <div v-if="order.submitted_images?.length" class="assets">
            <div v-for="(asset, i) in order.submitted_images" :key="`${asset.id}-${i}`" class="asset">
              <video v-if="asset.type === 'video'" :src="asset.url" controls />
              <img v-else :src="asset.url" :alt="`成片 ${i + 1}`" loading="lazy" @click="lightbox = asset.url" />
              <button type="button" class="del" @click="removeAsset(i)">×</button>
            </div>
          </div>
          <AppButton v-if="order.status === 'shooting'" class="submit-btn" :disabled="submitting || !photoReady || !videoReady"
            @click="submit">{{ submitting ? '提交中…' : '提交成片' }}</AppButton>
          <p v-if="!photoReady" class="hint">还差 {{ minPhotos - photos.length }} 张图片，达标后可提交</p>
          <p v-else-if="!videoReady" class="hint">该任务要求视频，请上传后再提交</p>
        </template>

        <div v-if="order.status === 'submitted'" class="done-note">✓ 成片已提交，等待商家审核（{{ fmt(order.submitted_at) }}）</div>
      </section>

      <!-- 寄回 -->
      <section v-if="order.status === 'submitted' || order.status === 'returning'" class="card">
        <div class="sec-title">寄回样品</div>
        <div v-if="order.return_no" class="done-note">✓ 已寄回：{{ order.return_no }}</div>
        <template v-else>
          <div class="return-row">
            <input v-model="returnNo" type="text" placeholder="填写寄回快递单号" />
            <button type="button" :disabled="returning" @click="doReturn">{{ returning ? '提交中…' : '确认寄回' }}</button>
          </div>
        </template>
      </section>

      <!-- 时间线 -->
      <section v-if="order.timeline?.length" class="card">
        <div class="sec-title">订单记录</div>
        <div v-for="(t, i) in [...order.timeline].reverse()" :key="i" class="timeline">
          <span>{{ fmt(t.created_at) }}</span>
          <b>{{ labelOf(ORDER_STATUS_LABELS, t.to_status) }}</b>
          <em>{{ t.note || '' }}</em>
        </div>
      </section>
    </template>

    <!-- 图片放大 -->
    <div v-if="lightbox" class="mask" @click="lightbox = null">
      <img :src="lightbox" alt="大图" />
    </div>
  </div>
</template>

<style scoped>
.nav { height: 50px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; padding: 0 14px; gap: 10px; position: sticky; top: 0; z-index: 15; }
.nav-back { width: 30px; height: 30px; border: none; background: transparent; display: flex; align-items: center; justify-content: center; cursor: pointer; color: var(--ink-2); }
.nav-title { font-size: 15px; font-weight: 700; flex: 1; }
.state { text-align: center; color: var(--ink-3); padding: 80px 0; font-size: 12px; }
.card, .hero { background: #fff; border: 1px solid var(--line); border-radius: 12px; margin: 12px 14px; padding: 14px; }
.hero { margin-top: 12px; }
.hero-top { display: flex; gap: 12px; }
.thumb { width: 76px; height: 76px; border-radius: 10px; background: #F2F3F6; overflow: hidden; flex: none; display: flex; align-items: center; justify-content: center; }
.thumb img { width: 100%; height: 100%; object-fit: cover; }
.hero-info { flex: 1; min-width: 0; }
.hero-info h2 { font-size: 15px; margin: 0 0 7px; line-height: 1.4; }
.tags { display: flex; gap: 6px; }
.tag { font-size: 10px; background: var(--brand-soft); color: var(--brand); padding: 2px 6px; border-radius: 4px; }
.tag.g { background: #E6F6EF; color: #0E9F6E; }
.commission { margin-top: 8px; }
.commission small { font-size: 10px; color: var(--ink-3); margin-right: 6px; }
.commission b { color: var(--accent); font-size: 17px; }
.sec-title { font-size: 12px; font-weight: 800; margin-bottom: 11px; display: flex; align-items: center; gap: 8px; }
.sub-title { font-size: 11px; font-weight: 700; color: var(--ink-2); margin: 14px 0 8px; }
.steps { display: flex; }
.step { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 5px; position: relative; }
.step i { width: 21px; height: 21px; border-radius: 50%; background: #EFF0F4; color: var(--ink-3); font-size: 10px; font-style: normal; font-weight: 800; display: flex; align-items: center; justify-content: center; z-index: 2; }
.step.done i { background: var(--brand); color: #fff; }
.step.now i { background: var(--accent); color: #fff; }
.step em { font-size: 9px; color: var(--ink-3); font-style: normal; }
.step:after { content: ""; position: absolute; top: 10px; left: 50%; width: 100%; height: 2px; background: #EFF0F4; z-index: 1; }
.step.done:after { background: var(--brand); }
.step:last-child:after { display: none; }
.kv { display: flex; justify-content: space-between; font-size: 12px; padding: 7px 0; border-bottom: 1px solid var(--line); }
.kv span { color: var(--ink-3); }
.requirement { font-size: 12px; line-height: 1.8; color: var(--ink-2); margin: 0 0 10px; }
.rule-row { display: flex; gap: 14px; font-size: 11px; color: var(--ink-3); background: #F8F8FB; padding: 9px 11px; border-radius: 7px; }
.rule-row b { color: var(--accent); }
.rule-row .need { color: #DC2626; font-weight: 700; }
.ref-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px; }
.ref-grid img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 7px; cursor: pointer; }
.link-row { display: flex; gap: 8px; align-items: center; padding: 8px 0; border-bottom: 1px solid var(--line); }
.link-row a { flex: 1; font-size: 12px; color: var(--brand); display: flex; align-items: center; gap: 5px; text-decoration: none; font-weight: 600; }
.link-row .icon { width: 13px; height: 13px; }
.link-row button { border: 1px solid var(--line); background: #fff; border-radius: 6px; padding: 5px 10px; font-size: 10px; cursor: pointer; }
.counter { font-size: 10px; background: #FEF0F0; color: #DC2626; padding: 2px 7px; border-radius: 9px; }
.counter.ok { background: #E6F6EF; color: #0E9F6E; }
.start-btn { width: 100%; border: 1px solid var(--brand); background: var(--brand-soft); color: var(--brand); border-radius: 9px; padding: 12px; font-size: 13px; font-weight: 700; cursor: pointer; }
.upload { display: flex; align-items: center; justify-content: center; gap: 7px; border: 1px dashed var(--line); border-radius: 9px; padding: 20px; margin: 10px 0; color: var(--ink-2); font-size: 12px; font-weight: 600; cursor: pointer; background: #FAFAFC; }
.upload input { display: none; }
.upload .icon { width: 17px; height: 17px; }
.assets { display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px; }
.asset { position: relative; aspect-ratio: 1; border-radius: 8px; overflow: hidden; background: #F2F3F6; }
.asset img, .asset video { width: 100%; height: 100%; object-fit: cover; }
.asset .del { position: absolute; top: 3px; right: 3px; width: 19px; height: 19px; border: none; border-radius: 50%; background: rgba(0,0,0,.55); color: #fff; font-size: 13px; line-height: 1; cursor: pointer; }
.submit-btn { width: 100%; margin-top: 11px; }
.hint { font-size: 10px; color: var(--ink-3); text-align: center; margin: 8px 0 0; }
.done-note { font-size: 12px; color: #0E9F6E; background: #E6F6EF; padding: 10px; border-radius: 7px; }
.return-row { display: flex; gap: 8px; }
.return-row input { flex: 1; border: 1px solid var(--line); border-radius: 8px; padding: 10px; font-size: 12px; outline: none; }
.return-row button { border: none; background: var(--brand); color: #fff; border-radius: 8px; padding: 0 14px; font-size: 12px; font-weight: 700; cursor: pointer; }
.timeline { display: flex; gap: 8px; align-items: baseline; padding: 6px 0; border-bottom: 1px solid var(--line); font-size: 11px; }
.timeline span { color: var(--ink-3); }
.timeline b { color: var(--brand); }
.timeline em { font-style: normal; color: var(--ink-2); flex: 1; }
.mask { position: fixed; inset: 0; background: rgba(0,0,0,.85); display: flex; align-items: center; justify-content: center; z-index: 100; }
.mask img { max-width: 92vw; max-height: 88vh; object-fit: contain; }
</style>
