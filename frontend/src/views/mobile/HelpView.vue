<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

/** 常见问题：报名、样品、成片、佣金四大类 */
const FAQS = [
  {
    q: '为什么我无法报名任务？',
    a: '报名需要满足三个条件：① 完善达人资料（身高、体重、三围、用户类型）；② 上传至少 6 张日常照片；③ 填写收货地址。可在「我的 → 完善资料」中按引导完成，全部就绪后即可正常报名。',
  },
  {
    q: '寄拍和赠拍有什么区别？',
    a: '寄拍：商家寄出样品，拍摄完成后需要寄回商品，佣金相对较高；赠拍：样品直接赠送，无需寄回，佣金相对较低。任务卡片和详情页都会标注类型。',
  },
  {
    q: '收到样品后要注意什么？',
    a: '务必先拍「开箱验货视频」全程留证，核对商品与描述是否一致、有无破损。如有问题第一时间联系商家，避免拍摄完成后产生纠纷。',
  },
  {
    q: '成片提交后多久审核？',
    a: '商家会在收到成片后尽快审核（通常 24-48 小时）。审核通过后订单进入「待寄回」；若被驳回，会在驳回原因中说明，修改后可重新提交。',
  },
  {
    q: '佣金什么时候到账？如何提现？',
    a: '订单完成（商家确认收货）后佣金自动入账。可在「我的 → 我的钱包」申请提现，提现前需完成支付宝实名认证（真实姓名 + 支付宝账号 + 手机号）。',
  },
  {
    q: '平台会收取押金或培训费吗？',
    a: '不会。星拍平台全程不向达人收取任何押金、保证金、培训费或「信誉分」充值。任何以平台或商家名义要求先转账的，都是诈骗，请立即举报。',
  },
  {
    q: '样品的来回运费谁承担？',
    a: '默认由商家承担往返运费（任务详情中会标注「佣金含往返运费」）；部分任务约定达人承担寄回运费，报名前请仔细阅读任务要求。',
  },
]

const open = ref(-1)

function toggle(i) {
  open.value = open.value === i ? -1 : i
}

function back() {
  router.push('/m/me')
}
</script>

<template>
  <div class="page page--plain">
    <div class="nav">
      <button class="nav-back" type="button" @click="back"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">帮助中心</div>
    </div>

    <p class="lead">常见问题快速解答；未覆盖的问题可在社区发帖或联系商家沟通。</p>

    <div class="faq-list">
      <div v-for="(f, i) in FAQS" :key="i" class="faq" :class="{ open: open === i }">
        <button class="faq-q" type="button" @click="toggle(i)">
          <span>{{ f.q }}</span>
          <svg class="icon" :class="{ flip: open === i }"><use href="#i-right" /></svg>
        </button>
        <p v-if="open === i" class="faq-a">{{ f.a }}</p>
      </div>
    </div>

    <div class="contact">
      <b>仍然需要帮助？</b>
      <span>可在社区发帖描述问题，或通过任务详情页联系发布商家。</span>
      <button type="button" @click="router.push('/m/community')">前往社区</button>
    </div>
  </div>
</template>

<style scoped>
.nav { height: 50px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; padding: 0 14px; gap: 10px; position: sticky; top: 0; z-index: 15; }
.nav-back { width: 32px; height: 32px; border: none; background: transparent; display: flex; align-items: center; justify-content: center; cursor: pointer; color: var(--ink-2); border-radius: 8px; }
.nav-title { font-size: 15px; font-weight: 700; }
.lead { font-size: 11px; color: var(--ink-3); padding: 14px 16px 4px; margin: 0; line-height: 1.7; }
.faq-list { padding: 8px 14px 0; display: flex; flex-direction: column; gap: 9px; }
.faq { background: #fff; border: 1px solid var(--line); border-radius: 11px; overflow: hidden; }
.faq.open { border-color: var(--brand); }
.faq-q { width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 13px 14px; border: none; background: transparent; font-size: 13px; font-weight: 700; color: var(--ink); text-align: left; cursor: pointer; font-family: inherit; }
.faq-q .icon { width: 14px; height: 14px; color: var(--ink-3); transition: transform .2s; flex: none; }
.faq-q .icon.flip { transform: rotate(90deg); color: var(--brand); }
.faq-a { margin: 0; padding: 0 14px 13px; font-size: 12px; color: var(--ink-2); line-height: 1.8; }
.contact { margin: 18px 14px 30px; background: #fff; border: 1px solid var(--line); border-radius: 12px; padding: 16px; display: flex; flex-direction: column; gap: 6px; }
.contact b { font-size: 13px; }
.contact span { font-size: 11px; color: var(--ink-3); line-height: 1.7; }
.contact button { margin-top: 8px; border: none; background: var(--brand); color: #fff; border-radius: 9px; padding: 11px; font-size: 13px; font-weight: 700; cursor: pointer; font-family: inherit; }
</style>
