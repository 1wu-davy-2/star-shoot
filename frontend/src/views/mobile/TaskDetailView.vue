<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusTag from '@/components/StatusTag.vue'
import AppButton from '@/components/AppButton.vue'
import { tasksApi } from '@/api/modules/tasks'
import { chatApi } from '@/api/modules/chat'
import { TASK_CATEGORY_LABELS, TASK_TYPE_LABELS, labelOf } from '@/constants/enums'

const route = useRoute()
const router = useRouter()
const taskId = route.params.id
const applied = ref(false)
const applying = ref(false)
// 联系商家防重复点击（获取会话接口幂等性由后端保证，这里只挡连点）
const contacting = ref(false)

// 真实任务详情（失败时模板回落到静态演示文案，保证页面仍可看）
const task = ref(null)
const activeImage = ref('')

// 报名前置资料校验：缺失项弹半屏引导，不继续调用报名接口
const MISSING_META = {
  profile: { label: '完善基本资料', desc: '身高 / 体重 / 三围 / 用户类型等信息', target: '/m/onboarding/basic' },
  photos: { label: '上传日常照片（至少 6 张）', desc: '用于商家挑选时参考的近期生活照', target: '/m/onboarding/basic' },
  address: { label: '填写收货地址', desc: '寄拍任务需寄出样品，必须有可用地址', target: '/m/onboarding/address' },
}
const readinessOpen = ref(false)
const missing = ref([])

const missingItems = computed(() => missing.value.map((key) => (
  MISSING_META[key] || { label: key, desc: '', target: '/m/onboarding/basic' }
)).filter(Boolean))

// 去完善：基本资料/照片同页，地址单独一页
const needBasic = computed(() => missing.value.includes('profile') || missing.value.includes('photos'))
const needAddress = computed(() => missing.value.includes('address'))

onMounted(async () => {
  try {
    const data = await tasksApi.getTaskDetail(taskId)
    task.value = data || null
    activeImage.value = data?.cover_url || ''
    // 以后端为准同步报名状态（刷新/重新进入都不会再显示「立即报名」）
    applied.value = Boolean(data?.applied)
  } catch (e) {
    // 离线/接口异常：保留静态演示内容
  }
})

/** 联系商家：发起（获取）会话并进入聊天，携带任务上下文 */
async function contactMerchant() {
  if (contacting.value) return
  const uid = task.value?.user
  if (!uid) { toast('商家信息加载中，请稍候'); return }
  contacting.value = true
  try {
    const conv = await chatApi.openConversation({ peer_id: uid, task_id: task.value.id })
    router.push({ path: `/m/chat/${conv.id}`, query: { from: 'task', taskId: String(task.value.id) } })
  } catch (e) {
    toast(e?.message || '发起沟通失败')
  } finally {
    contacting.value = false
  }
}

function pickImage(url) {
  activeImage.value = url
}

const previewRef = ref('')
async function copyRef(url) {
  try { await navigator.clipboard.writeText(url); toast('链接已复制，可粘贴到对应平台查看') }
  catch { toast(`请手动复制：${url}`) }
}

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

/**
 * 返回来源页：
 * - from=tasks（我的任务）→ 回我的任务列表
 * - from=user → 回该用户主页
 * - 无来源（从首页任务大厅进入等）→ 回首页
 * 与 ChatDetailView 的 goBack 保持同一套 query 约定。
 */
function goBack() {
  const from = route.query.from
  if (from === 'tasks') {
    router.push('/m/tasks')
    return
  }
  if (from === 'user' && route.query.userId) {
    router.push(`/m/user/${route.query.userId}`)
    return
  }
  router.push('/m/home')
}

/** 后端 400 PROFILE_INCOMPLETE 与本地 readiness 校验共用同一套提示 */
function openReadiness(list) {
  missing.value = Array.isArray(list) && list.length ? list : ['profile']
  readinessOpen.value = true
}

function goFix(target) {
  readinessOpen.value = false
  // 带上来源与任务 ID，完善页的返回按钮可回到本任务详情
  router.push({ path: target, query: { from: 'task', taskId: taskId } })
}

async function join() {
  if (applied.value) {
    toast('你已报名该任务')
    return
  }
  if (applying.value) return
  applying.value = true

  // 1) 报名前先校验资料完整度（资料/照片/收货地址）
  try {
    const readiness = await tasksApi.getReadiness()
    if (readiness && readiness.ready === false) {
      openReadiness(readiness.missing)
      applying.value = false
      return
    }
  } catch (e) {
    // readiness 不可用时交给报名接口的 PROFILE_INCOMPLETE 兜底
  }

  // 2) 资料齐全才真正报名
  try {
    await tasksApi.applyTask(taskId, {})
    applied.value = true
    toast('报名成功！等待商家审核')
  } catch (e) {
    const payload = e?.response?.data
    const code = e?.code || payload?.code
    const msg = e?.message || payload?.message || ''
    if (code === 'PROFILE_INCOMPLETE') {
      openReadiness(payload?.data?.missing)
    } else if (msg.includes('已报名')) {
      // 后端认为已报名（例如别处已提交）→ 同步状态，避免用户反复点击
      applied.value = true
      toast('你已报名该任务')
    } else {
      toast(msg || '报名失败，请稍后重试')
    }
  } finally {
    applying.value = false
  }
}
</script>

<template>
  <div class="page page--plain detail-page">
    <div class="nav">
      <button class="nav-back" type="button" @click="goBack"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">任务详情</div>
      <button class="nav-act" type="button" @click="toast('已复制分享链接')"><svg class="icon"><use href="#i-right" /></svg></button>
    </div>

    <div class="detail-hero">
      <img v-if="activeImage" :src="activeImage" :alt="task?.title || '商品图'" loading="lazy" />
      <svg v-else><use href="#g-dress" /></svg>
    </div>
    <div v-if="(task?.image_urls || []).length > 1" class="detail-thumbs">
      <img
        v-for="url in task.image_urls" :key="url" :src="url"
        alt="商品图" loading="lazy" :class="{ active: url === activeImage }"
        @click="pickImage(url)"
      />
    </div>

    <div class="detail-body">
      <div class="detail-card">
        <div class="card-top"><StatusTag text="急招" /><span class="mini muted">2 小时前发布</span></div>
        <h3>{{ task?.title || '蓝色碎花连衣裙 · 春夏新品买家秀' }}</h3>
        <div class="detail-price"><b>¥{{ task?.commission || 180 }}</b><span>佣金 · 含往返运费</span></div>
        <div class="detail-tags">
          <span class="tag b">{{ labelOf(TASK_CATEGORY_LABELS, task?.category, '服饰') }}</span>
          <span class="tag gray">{{ labelOf(TASK_TYPE_LABELS, task?.type, '寄拍') }}</span>
          <span class="tag gray" v-if="task?.image_count">实拍图 {{ task.image_count }} 张</span>
        </div>
      </div>

      <div class="detail-card">
        <div class="mini-title">拍摄要求</div>
        <div class="req">
          <div><label>交付数量</label><b>3 张平面图</b></div>
          <div><label>拍摄风格</label><b>清新自然</b></div>
          <div><label>交付期限</label><b>收货后 3 天</b></div>
          <div><label>发布平台</label><b>小红书（可选）</b></div>
        </div>
        <p class="req-desc">{{ task?.requirement || '需展示全身效果与面料细节，图片干净无水印；原图一并交付，商家审核通过后结算佣金。' }}</p>
      </div>

      <div class="detail-card" v-if="task?.min_photos || task?.require_video || task?.reference_images?.length || task?.reference_links?.length">
        <div class="mini-title">拍摄交付要求</div>
        <div class="photo-rules">
          <span>最少返图 <b>{{ task?.min_photos || 3 }} 张</b></span>
          <span class="v" :class="{ need: task?.require_video }">{{ task?.require_video ? '需要视频' : '不要求视频' }}</span>
        </div>
        <template v-if="task?.reference_images?.length">
          <div class="mini-title" style="margin-top:12px">商家参考样式（点击放大）</div>
          <div class="ref-grid">
            <img v-for="(img, i) in task.reference_images" :key="i" :src="img.url || img"
              :alt="`参考图 ${i + 1}`" loading="lazy" @click="previewRef = img.url || img" />
          </div>
        </template>
        <template v-if="task?.reference_links?.length">
          <div class="mini-title" style="margin-top:12px">参考链接</div>
          <div class="ref-link" v-for="(link, i) in task.reference_links" :key="i">
            <a :href="link.url" target="_blank" rel="noopener noreferrer">{{ link.platform }} · 跳转查看 ↗</a>
            <button type="button" @click="copyRef(link.url)">复制</button>
          </div>
        </template>
      </div>

      <div class="detail-card">
        <div class="mini-title">发布商家</div>
        <div class="merchant">
          <div class="av">商</div>
          <div style="flex:1"><b>烟雨楼台服饰旗舰店</b><span>企业已认证 · 好评率 98%</span></div>
          <button class="contact-btn" type="button" @click="contactMerchant">联系商家</button>
        </div>
      </div>

      <div class="detail-card">
        <div class="mini-title">任务流程</div>
        <div class="tl">
          <div v-for="(step, i) in ['报名并被选中', '商家寄出样品', '收货拍摄', '提交成片审核', '寄回商品 · 结算']" :key="i" class="tl-item">
            <i class="tl-dot"></i>
            <div><b>{{ step }}</b><span>{{ ['提交模卡，等待商家审核', '填写收货地址，等待快递', '先验货录像，按脚本拍摄', '上传图片，商家确认', '填写寄回单号，平台放款'][i] }}</span></div>
          </div>
        </div>
      </div>

      <div class="warn">平台提示：任何要求先交钱、刷单或充值"信誉分"的行为均为诈骗。收货请全程录像留证。</div>
    </div>

    <div class="detail-bar">
      <div class="bar-info"><span class="price"><small>佣金 </small><b>¥{{ task?.commission || 180 }}</b></span><div class="mini muted">剩 {{ task?.remaining_quantity ?? 5 }} 个名额 · ID {{ taskId }}</div></div>
      <div class="bar-acts">
        <AppButton class="chat-btn" variant="line" size="sm" :loading="contacting" @click="contactMerchant">
          <svg class="icon"><use href="#i-chat" /></svg>联系商家
        </AppButton>
        <AppButton class="join-btn" variant="primary" :class="applied ? 'joined' : ''" :loading="applying" :disabled="applied" @click="join">{{ applied ? '已报名' : '立即报名' }}</AppButton>
      </div>
    </div>

    <div v-if="readinessOpen" class="sheet-mask" @click.self="readinessOpen = false">
      <div class="sheet">
        <div class="sheet-head">
          <h3>报名前请先完善资料</h3>
          <button class="sheet-close" type="button" @click="readinessOpen = false">
            <svg class="icon"><use href="#i-plus" /></svg>
          </button>
        </div>
        <p class="sheet-tip">商家挑选达人时会查看以下信息，完善后即可报名。</p>
        <div class="miss-list">
          <div v-for="item in missingItems" :key="item.label" class="miss">
            <span class="miss-ico"><svg class="icon"><use href="#i-edit" /></svg></span>
            <div>
              <b>{{ item.label }}</b>
              <span>{{ item.desc }}</span>
            </div>
          </div>
        </div>
        <div class="sheet-acts">
          <AppButton v-if="needBasic" variant="primary" @click="goFix('/m/onboarding/basic')">去完善资料</AppButton>
          <AppButton v-if="needAddress" variant="ghost" @click="goFix('/m/onboarding/address')">填写收货地址</AppButton>
        </div>
      </div>
    </div>
  <div v-if="previewRef" class="ref-mask" @click="previewRef = ''"><img :src="previewRef" alt="参考大图" /></div>
  </div>
</template>

<style scoped>
.detail-page { padding-bottom: 80px; }
.card-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.detail-hero { background: #EDF0F7; height: 210px; display: flex; align-items: center; justify-content: center; }
.detail-hero { overflow: hidden; }
.detail-hero > img { width: 100%; height: 100%; object-fit: cover; display: block; }
.detail-hero > svg { width: 110px; height: 110px; color: #7A86A8; stroke: currentColor; fill: none; stroke-width: 1.2; stroke-linecap: round; stroke-linejoin: round; }
.detail-thumbs { display: flex; gap: 8px; padding: 10px 16px 0; overflow-x: auto; scrollbar-width: none; }
.detail-thumbs::-webkit-scrollbar { display: none; }
.detail-thumbs img { width: 56px; height: 56px; border-radius: 8px; object-fit: cover; flex: none; border: 2px solid transparent; cursor: pointer; }
.detail-thumbs img.active { border-color: var(--brand); }
.detail-body { padding: 14px; }
.detail-card { background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 14px; margin-bottom: 10px; }
.detail-card h3 { font-size: 15px; margin: 0 0 8px; font-weight: 700; line-height: 1.45; }
.mini-title { font-size: 13px; font-weight: 700; margin-bottom: 10px; }
.detail-price { display: flex; align-items: baseline; gap: 6px; margin-bottom: 9px; }
.detail-price b { font-size: 25px; color: var(--accent); font-weight: 800; letter-spacing: -.5px; }
.detail-price span { font-size: 10px; color: var(--ink-3); }
.detail-tags { display: flex; gap: 5px; flex-wrap: wrap; }
.req { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.req div { background: var(--bg); border-radius: 8px; padding: 9px 10px; }
.req label { font-size: 9px; color: var(--ink-3); display: block; }
.req b { font-size: 12px; font-weight: 700; }
.req-desc { font-size: 11px; color: var(--ink-2); line-height: 1.7; margin: 10px 0 0; }
.merchant { display: flex; align-items: center; gap: 9px; }
.ref-mask { position: fixed; inset: 0; background: rgba(0,0,0,.85); display: flex; align-items: center; justify-content: center; z-index: 100; }
.ref-mask img { max-width: 92vw; max-height: 88vh; object-fit: contain; }
.ref-mask { position: fixed; inset: 0; background: rgba(0,0,0,.85); display: flex; align-items: center; justify-content: center; z-index: 100; }
.ref-mask img { max-width: 92vw; max-height: 88vh; object-fit: contain; }
.photo-rules { display: flex; gap: 12px; font-size: 11px; color: var(--ink-3); background: #F8F8FB; padding: 9px 11px; border-radius: 7px; }
.photo-rules b { color: var(--accent); }
.photo-rules .need { color: #DC2626; font-weight: 700; }
.ref-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px; }
.ref-grid img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 7px; cursor: pointer; }
.ref-link { display: flex; gap: 8px; align-items: center; padding: 7px 0; border-bottom: 1px solid var(--line); }
.ref-link a { flex: 1; font-size: 11px; color: var(--brand); text-decoration: none; }
.ref-link button { border: 1px solid var(--line); background: #fff; border-radius: 6px; padding: 4px 9px; font-size: 10px; cursor: pointer; }
.photo-rules { display: flex; gap: 12px; font-size: 11px; color: var(--ink-3); background: #F8F8FB; padding: 9px 11px; border-radius: 7px; }
.photo-rules b { color: var(--accent); }
.photo-rules .need { color: #DC2626; font-weight: 700; }
.ref-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px; }
.ref-grid img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 7px; cursor: pointer; }
.ref-link { display: flex; gap: 8px; align-items: center; padding: 7px 0; border-bottom: 1px solid var(--line); }
.ref-link a { flex: 1; font-size: 11px; color: var(--brand); text-decoration: none; }
.ref-link button { border: 1px solid var(--line); background: #fff; border-radius: 6px; padding: 4px 9px; font-size: 10px; cursor: pointer; }
.contact-btn { border: 1px solid var(--brand); background: var(--brand-soft); color: var(--brand); font-size: 11px; font-weight: 700; padding: 7px 12px; border-radius: 8px; cursor: pointer; font-family: inherit; flex: none; }
.contact-btn:active { opacity: .8; }
.merchant .av { width: 34px; height: 34px; border-radius: 9px; background: #DDE7F5; color: #4A6B96; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 12px; }
.merchant b { font-size: 12px; display: block; }
.merchant span { font-size: 10px; color: var(--ink-3); }
.tl { margin-top: 8px; }
.tl-item { display: flex; gap: 10px; position: relative; padding-bottom: 13px; }
.tl-item:last-child { padding-bottom: 0; }
.tl-item:before { content: ""; position: absolute; left: 6px; top: 15px; bottom: 0; width: 1px; background: var(--line); }
.tl-item:last-child:before { display: none; }
.tl-dot { width: 13px; height: 13px; border-radius: 50%; border: 3px solid var(--brand); background: #fff; flex: none; margin-top: 2px; position: relative; z-index: 2; }
.tl-item b { font-size: 11px; display: block; }
.tl-item span { font-size: 10px; color: var(--ink-3); }
.warn { background: #FFFAF0; border: 1px solid #F5E3BF; color: #8A6416; border-radius: 8px; padding: 10px; font-size: 10px; line-height: 1.7; }
.detail-bar { position: fixed; bottom: 0; left: 50%; transform: translateX(-50%); width: 100%; max-width: 390px; background: #fff; border-top: 1px solid var(--line); padding: 10px 14px 12px; display: flex; align-items: center; gap: 10px; z-index: 20; }
.detail-bar .bar-info { margin-right: auto; min-width: 0; }
.detail-bar .bar-info .mini { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.detail-bar .price { white-space: nowrap; display: block; }
.detail-bar .price b { font-size: 18px; }
/* 右侧按钮组：聊天（次要） + 报名（主要），整体不参与压缩 */
.detail-bar .bar-acts { display: flex; align-items: center; gap: 8px; flex: none; }
.detail-bar :deep(.btn) { width: auto; flex: none; padding: 12px; }
.detail-bar :deep(.chat-btn) { flex: none; padding: 0 10px; height: 40px; font-size: 11px; gap: 4px; white-space: nowrap; }
.detail-bar :deep(.chat-btn .icon) { width: 13px; height: 13px; }
.detail-bar :deep(.join-btn) { flex: none; padding: 0 16px; height: 40px; min-width: 104px; white-space: nowrap; }
.detail-bar :deep(.joined) { background: var(--success); }

/* 报名前资料校验 · 底部半屏 */
.sheet-mask { position: fixed; inset: 0; background: rgba(26, 29, 41, .38); z-index: 40; display: flex; align-items: flex-end; justify-content: center; }
.sheet {
  width: 100%; max-width: 390px; background: #fff;
  border-radius: 16px 16px 0 0; padding: 16px 16px 20px;
  animation: rise .22s ease-out;
}
@keyframes rise { from { transform: translateY(16px); opacity: .6; } to { transform: translateY(0); opacity: 1; } }
.sheet-head { display: flex; align-items: center; justify-content: space-between; }
.sheet-head h3 { font-size: 15px; font-weight: 800; }
.sheet-close { width: 26px; height: 26px; border: none; background: var(--bg); border-radius: 8px; display: flex; align-items: center; justify-content: center; color: var(--ink-3); transform: rotate(45deg); }
.sheet-close .icon { width: 14px; height: 14px; }
.sheet-tip { font-size: 11px; color: var(--ink-3); line-height: 1.7; margin: 6px 0 14px; }
.miss-list { display: flex; flex-direction: column; gap: 8px; margin-bottom: 16px; }
.miss { display: flex; align-items: flex-start; gap: 9px; background: var(--bg); border-radius: 10px; padding: 10px 11px; }
.miss-ico { width: 26px; height: 26px; border-radius: 8px; background: var(--brand-soft); color: var(--brand); display: flex; align-items: center; justify-content: center; flex: none; }
.miss-ico .icon { width: 14px; height: 14px; }
.miss b { font-size: 12px; display: block; }
.miss span { font-size: 10px; color: var(--ink-3); line-height: 1.6; }
.sheet-acts { display: flex; flex-direction: column; gap: 8px; }
</style>
