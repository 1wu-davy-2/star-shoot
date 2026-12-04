<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

/** 两类协议：terms 用户协议 / privacy 隐私政策 */
const TABS = [
  { key: 'terms', label: '用户协议' },
  { key: 'privacy', label: '隐私政策' },
]

const active = ref(route.query.type === 'privacy' ? 'privacy' : 'terms')

const TERMS = [
  {
    h: '一、服务说明',
    p: '星拍（StarPick）是连接商家与拍摄达人的寄拍 / 赠拍履约平台。商家发布拍摄任务并寄出样品，达人接单拍摄并提交成片，平台提供任务审核、履约跟踪与资金结算服务。',
  },
  {
    h: '二、账号与实名',
    p: '你需使用真实手机号注册，并对账号下的全部行为负责。提现前须完成支付宝实名认证，真实姓名与账号必须一致，否则平台有权拒绝提现。',
  },
  {
    h: '三、达人义务',
    p: '达人应保证提交的成片为本人实拍原创，不得盗用他人图片、不得使用 AI 生成或合成内容冒充实拍。成片须符合商家在任务中列明的返图数量、视频与拍摄要求。',
  },
  {
    h: '四、佣金与结算',
    p: '佣金金额以任务页面展示为准，并按下单时你的等级享受对应加成。订单经商家验收通过后佣金入账，可在「我的钱包」申请提现，最低提现 50 元且须为 50 的整数倍。',
  },
  {
    h: '五、样品与寄回',
    p: '寄拍任务的样品所有权归商家所有，达人须在约定期限内寄回并填写真实物流单号；赠拍任务的样品由达人自留。样品损坏、丢失或逾期未寄回，商家可要求赔偿。',
  },
  {
    h: '六、违规处理',
    p: '存在刷单、虚假成片、恶意差评、私下交易等行为的，平台可视情节采取警告、限制报名、封禁账号、扣除违规所得等措施。',
  },
  {
    h: '七、协议变更',
    p: '平台可能根据业务需要更新本协议，更新后在应用内公示。继续使用即视为接受更新后的条款。',
  },
]

const PRIVACY = [
  {
    h: '一、我们收集的信息',
    p: '为完成撮合与履约，我们会收集：手机号（账号与登录）、身材数据与日常照片（商家挑选达人的依据）、收货地址（样品寄送）、支付宝实名信息（提现打款）、订单与成片内容（履约凭证）。',
  },
  {
    h: '二、信息的使用',
    p: '上述信息仅用于账号识别、任务匹配、样品寄送、资金结算与纠纷处理。身材数据与日常照片仅对已通过平台审核的商家可见，不在社区公开展示。',
  },
  {
    h: '三、敏感信息保护',
    p: '支付宝真实姓名与账号属于敏感信息，采用加密方式存储，仅在提现打款与必要的合规审查时使用，日志中不记录完整账号。',
  },
  {
    h: '四、信息的共享',
    p: '除为完成履约而向对应商家提供必要信息、或依据法律法规要求配合有权机关外，我们不会向第三方出售或提供你的个人信息。',
  },
  {
    h: '五、你的权利',
    p: '你可以随时在「我的」中查看、修改个人资料与收货地址，管理日常照片，或申请注销账号。注销后我们将按法规要求删除或匿名化处理你的个人信息。',
  },
  {
    h: '六、Cookie 与本地存储',
    p: '我们使用浏览器本地存储保存登录状态与界面偏好（例如品类展开状态），不用于跨站追踪。你可随时清理缓存，这不会影响账号数据。',
  },
  {
    h: '七、联系我们',
    p: '如对个人信息处理有疑问，可通过「关于星拍 → 联系我们」或 support@starpick.demo 与我们联系。',
  },
]

const sections = computed(() => (active.value === 'privacy' ? PRIVACY : TERMS))
const title = computed(() => (active.value === 'privacy' ? '隐私政策' : '用户协议'))

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push('/m/about')
}

function switchTab(key) {
  active.value = key
}
</script>

<template>
  <div class="page page--plain legal">
    <div class="nav">
      <button class="nav-back" type="button" @click="goBack"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">{{ title }}</div>
    </div>

    <div class="tabs">
      <button
        v-for="t in TABS" :key="t.key" type="button" class="tab"
        :class="{ active: active === t.key }" @click="switchTab(t.key)"
      >{{ t.label }}</button>
    </div>

    <div class="card">
      <p class="meta">生效日期：2026 年 12 月 1 日 · 版本 v1.0</p>
      <div v-for="s in sections" :key="s.h" class="sec">
        <h3>{{ s.h }}</h3>
        <p>{{ s.p }}</p>
      </div>
    </div>

    <p class="foot">
      本页面为演示版本内容，正式上线前需由法务审核并替换为正式文本。
    </p>
  </div>
</template>

<style scoped>
.nav { height: 50px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; padding: 0 14px; gap: 10px; position: sticky; top: 0; z-index: 15; }
.nav-back { width: 32px; height: 32px; border: none; background: transparent; display: flex; align-items: center; justify-content: center; cursor: pointer; color: var(--ink-2); border-radius: 8px; }
.nav-title { font-size: 15px; font-weight: 700; }

.tabs { display: flex; gap: 8px; padding: 12px 14px 0; }
.tab { flex: 1; border: 1px solid var(--line); background: #fff; border-radius: 9px; padding: 9px 0; font-size: 12px; font-weight: 700; color: var(--ink-2); cursor: pointer; }
.tab.active { background: var(--brand); border-color: var(--brand); color: #fff; }

.card { background: #fff; border: 1px solid var(--line); border-radius: 12px; margin: 12px 14px 0; padding: 16px; }
.meta { font-size: 10px; color: var(--ink-3); margin: 0 0 16px; padding-bottom: 12px; border-bottom: 1px solid var(--line-soft); }
.sec { display: block; margin-bottom: 18px; }
.sec:last-child { margin-bottom: 0; }
.sec h3 { display: block; font-size: 13px; font-weight: 800; margin: 0 0 7px; color: var(--ink-1); line-height: 1.6; white-space: nowrap; }
.sec p { display: block; font-size: 12px; line-height: 1.9; color: var(--ink-2); margin: 0; word-break: break-word; }

.foot { font-size: 10px; color: var(--ink-3); line-height: 1.7; text-align: center; padding: 16px 22px 32px; margin: 0; }
</style>
