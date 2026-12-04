<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

const VERSION = 'v1.0.0'
const BUILD = '2026-12'

const FEATURES = [
  { icon: 'i-list', title: '真实任务大厅', desc: '按品类、佣金、门槛筛选，商家发布任务后由平台审核上架' },
  { icon: 'i-star', title: '等级成长体系', desc: 'Lv1 新人到 Lv9 殿堂，完成单量越多，报名次数与佣金加成越高' },
  { icon: 'i-wallet', title: '平台担保结算', desc: '成片验收通过后佣金自动入账，提现到支付宝，全程留痕' },
  { icon: 'i-chat', title: '社区经验分享', desc: '成片可一键同步社区，和同行交流拍摄技巧与好物心得' },
]

const FLOW = [
  { step: '01', title: '完善资料', desc: '填写身材数据、上传日常照、设置收货地址' },
  { step: '02', title: '报名任务', desc: '在任务大厅挑选合适的寄拍 / 赠拍任务' },
  { step: '03', title: '拍摄交付', desc: '收到样品后按要求拍摄，上传成片与视频' },
  { step: '04', title: '结算到账', desc: '商家验收通过，佣金入账，可提现到支付宝' },
]

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push('/m/me')
}

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}
</script>

<template>
  <div class="page page--plain about">
    <div class="nav">
      <button class="nav-back" type="button" @click="goBack"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">关于星拍</div>
    </div>

    <div class="hero">
      <div class="logo"><svg class="icon"><use href="#i-camera" /></svg></div>
      <h1>星拍 StarPick</h1>
      <p class="ver">{{ VERSION }} · 寄拍赠拍履约平台</p>
      <p class="slogan">让每一次真实的拍摄，都值得被看见</p>
    </div>

    <div class="sec-title">我们做什么</div>
    <div class="card pad">
      <p class="intro">
        星拍是一个连接<strong>商家</strong>与<strong>拍摄达人</strong>的寄拍 / 赠拍履约平台。
        商家在平台发布拍摄任务并寄出样品，达人接单后按要求拍摄真实成片，
        平台负责审核、担保结算与内容沉淀 —— 让好商品被真实地拍出来、讲出去。
      </p>
      <div class="tags">
        <span class="tg">寄拍 · 需寄回</span>
        <span class="tg">赠拍 · 样品自留</span>
        <span class="tg">平台担保</span>
      </div>
    </div>

    <div class="sec-title">核心能力</div>
    <div class="card">
      <div v-for="(f, i) in FEATURES" :key="f.title" class="feat" :class="{ last: i === FEATURES.length - 1 }">
        <div class="feat-ico"><svg class="icon"><use :href="`#${f.icon}`" /></svg></div>
        <div>
          <b>{{ f.title }}</b>
          <span>{{ f.desc }}</span>
        </div>
      </div>
    </div>

    <div class="sec-title">接单流程</div>
    <div class="card pad">
      <div class="flow">
        <div v-for="(s, i) in FLOW" :key="s.step" class="flow-item">
          <div class="flow-num">{{ s.step }}</div>
          <div class="flow-txt">
            <b>{{ s.title }}</b>
            <span>{{ s.desc }}</span>
          </div>
          <div v-if="i < FLOW.length - 1" class="flow-line" />
        </div>
      </div>
    </div>

    <div class="sec-title">更多</div>
    <div class="menu">
      <div class="cell" @click="router.push('/m/help')">
        <span>帮助中心</span><svg class="icon"><use href="#i-right" /></svg>
      </div>
      <div class="cell" @click="router.push('/m/notices')">
        <span>平台公告</span><svg class="icon"><use href="#i-right" /></svg>
      </div>
      <div class="cell" @click="router.push({ path: '/m/legal', query: { type: 'terms' } })">
        <span>用户协议</span><svg class="icon"><use href="#i-right" /></svg>
      </div>
      <div class="cell" @click="router.push({ path: '/m/legal', query: { type: 'privacy' } })">
        <span>隐私政策</span><svg class="icon"><use href="#i-right" /></svg>
      </div>
      <div class="cell" @click="toast('客服邮箱：support@starpick.demo')">
        <span>联系我们</span><span class="cell-val">support@starpick.demo</span>
      </div>
    </div>

    <p class="footer">
      星拍不会以任何名义收取押金、培训费或信誉分充值费用。<br />
      任何要求先转账的接单信息均为诈骗，请立即举报。
    </p>
    <p class="copyright">© 2026 星拍 StarPick · 演示版本 {{ BUILD }}</p>
  </div>
</template>

<style scoped>
.nav { height: 50px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; padding: 0 14px; gap: 10px; position: sticky; top: 0; z-index: 15; }
.nav-back { width: 32px; height: 32px; border: none; background: transparent; display: flex; align-items: center; justify-content: center; cursor: pointer; color: var(--ink-2); border-radius: 8px; }
.nav-title { font-size: 15px; font-weight: 700; }

.hero { text-align: center; padding: 26px 20px 20px; }
.logo { width: 64px; height: 64px; border-radius: 18px; background: var(--brand); color: #fff; display: flex; align-items: center; justify-content: center; margin: 0 auto 14px; box-shadow: 0 8px 24px rgba(79,70,199,.28); }
.logo .icon { width: 30px; height: 30px; }
.hero h1 { font-size: 20px; font-weight: 800; margin: 0 0 6px; letter-spacing: -.3px; }
.ver { font-size: 11px; color: var(--ink-3); margin: 0 0 10px; }
.slogan { font-size: 12px; color: var(--ink-2); margin: 0; }

.sec-title { font-size: 12px; font-weight: 700; color: var(--ink-3); padding: 16px 16px 8px; }
.card { background: #fff; border: 1px solid var(--line); border-radius: 12px; margin: 0 14px; overflow: hidden; }
.card.pad { padding: 14px; }
.intro { font-size: 12px; line-height: 1.85; color: var(--ink-2); margin: 0 0 12px; }
.intro strong { color: var(--brand); font-weight: 700; }
.tags { display: flex; gap: 8px; flex-wrap: wrap; }
.tg { font-size: 10px; font-weight: 700; color: var(--brand); background: var(--brand-soft); padding: 4px 9px; border-radius: 6px; }

.feat { display: flex; gap: 11px; padding: 13px 14px; border-bottom: 1px solid var(--line-soft); }
.feat.last { border-bottom: none; }
.feat-ico { width: 34px; height: 34px; border-radius: 10px; background: var(--brand-soft); color: var(--brand); display: flex; align-items: center; justify-content: center; flex: none; }
.feat-ico .icon { width: 17px; height: 17px; }
.feat b { display: block; font-size: 13px; margin-bottom: 3px; }
.feat span { font-size: 10px; color: var(--ink-3); line-height: 1.6; }

.flow { display: flex; flex-direction: column; gap: 2px; }
.flow-item { position: relative; display: flex; gap: 11px; padding-bottom: 14px; }
.flow-item:last-child { padding-bottom: 0; }
.flow-num { width: 26px; height: 26px; border-radius: 8px; background: var(--brand-soft); color: var(--brand); font-size: 10px; font-weight: 800; display: flex; align-items: center; justify-content: center; flex: none; z-index: 1; }
.flow-txt b { display: block; font-size: 12px; margin-bottom: 2px; }
.flow-txt span { font-size: 10px; color: var(--ink-3); line-height: 1.6; }
.flow-line { position: absolute; left: 13px; top: 26px; bottom: 0; width: 1px; background: var(--line); }

.menu { background: #fff; border: 1px solid var(--line); border-radius: 12px; margin: 0 14px; overflow: hidden; }
.cell { display: flex; align-items: center; justify-content: space-between; padding: 13px 14px; font-size: 13px; font-weight: 600; cursor: pointer; border-bottom: 1px solid var(--line-soft); }
.cell:last-child { border-bottom: none; }
.cell .icon { width: 14px; height: 14px; color: var(--ink-3); }
.cell-val { font-size: 10px; color: var(--ink-3); font-weight: 400; }

.footer { font-size: 10px; color: var(--ink-3); line-height: 1.8; text-align: center; padding: 20px 24px 8px; margin: 0; }
.copyright { font-size: 9px; color: var(--ink-3); text-align: center; margin: 0; padding: 0 20px 30px; opacity: .8; }
</style>
