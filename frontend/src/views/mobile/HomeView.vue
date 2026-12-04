<script setup>
import TabBar from '@/components/TabBar.vue'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useTasksStore } from '@/stores/tasks'
import { communityApi } from '@/api/modules/community'
import { TASK_CATEGORY_LABELS, TASK_TYPE_LABELS, labelOf } from '@/constants/enums'

const router = useRouter()
const store = useTasksStore()
const keyword = ref('')

// 全部 + 后端 14 个品类（展示中文标签，筛选仍按中文与 store 对齐）
const ALL_CATEGORIES = ['全部', ...Object.values(TASK_CATEGORY_LABELS)]
const COLLAPSED_COUNT = 7 // 全部 + 前 6 个
const EXPAND_KEY = 'starpick.home.catsExpanded'

// 展开状态写入 sessionStorage：同一会话内切换页面不丢失
const catsExpanded = ref(readExpandState())
const visibleCategories = computed(() => (
  catsExpanded.value ? ALL_CATEGORIES : ALL_CATEGORIES.slice(0, COLLAPSED_COUNT)
))

function readExpandState() {
  try {
    return sessionStorage.getItem(EXPAND_KEY) === '1'
  } catch (e) {
    return false
  }
}

function toggleCats() {
  catsExpanded.value = !catsExpanded.value
  try {
    sessionStorage.setItem(EXPAND_KEY, catsExpanded.value ? '1' : '0')
  } catch (e) { /* 隐私模式下忽略 */ }
}

const FILTERS = ['推荐', '最新发布', '佣金最高', '低门槛', '赠拍']

// TODO: 后端 /tasks 就绪后由 store.fetchTasks() 覆盖；此处为高保真演示数据。
const MOCK_TASKS = [
  {
    id: 1, title: '蓝色碎花连衣裙 · 春夏新品买家秀', category: 'fashion', type: 'ship',
    commission: 180, thumb: 'th-1', icon: 'g-dress', applicants: 8, deadline: '2天后截止',
    tags: ['服饰', '3张图', '需寄回'], min_level: 1, created_at: '2026-11-29 09:20',
  },
  {
    id: 2, title: '复古哑光口红套装 · 小红书种草笔记', category: 'beauty', type: 'gift',
    commission: 260, thumb: 'th-2', icon: 'g-lipstick', applicants: 15, deadline: '4天后截止',
    tags: ['美妆', '图文+视频', '样品自留'], sample_keep: true, min_level: 2, created_at: '2026-11-29 10:05',
  },
  {
    id: 3, title: '珍珠耳环 · 平铺特写拍摄', category: 'accessory', type: 'ship',
    commission: 90, thumb: 'th-3', icon: 'g-ring', applicants: 5, deadline: '1天后截止',
    tags: ['饰品', '5张图', '需寄回'], min_level: 1, created_at: '2026-11-29 08:40',
  },
  {
    id: 4, title: '轻智能运动手环 · 15秒短视频', category: 'digital', type: 'ship',
    commission: 320, thumb: 'th-4', icon: 'g-watch', applicants: 3, deadline: '3天后截止',
    tags: ['数码', '短视频', '需寄回'], min_level: 3, created_at: '2026-11-29 11:10',
  },
  {
    id: 5, title: '亚麻托特包 · 通勤搭配图文', category: 'bag', type: 'gift',
    commission: 120, thumb: 'th-5', icon: 'g-bag', applicants: 20, deadline: '5天后截止',
    tags: ['箱包', '4张图', '样品自留'], sample_keep: true, min_level: 1, created_at: '2026-11-29 07:30',
  },
]

// 首页公告条：仅当有公告时展示最新/置顶一条
const topNotice = ref(null)

onMounted(() => {
  if (!store.tasks.length) store.tasks = MOCK_TASKS
  // 真实接口就绪后会覆盖演示数据；失败时保留演示数据
  store.fetchTasks()
  loadNotice()
})

async function loadNotice() {
  try {
    const data = await communityApi.getNotices({ page_size: 1 })
    const items = Array.isArray(data) ? data : (data?.items || data?.results || [])
    topNotice.value = items[0] || null
  } catch (e) {
    // 公告接口未就绪或为空时不展示公告条，不影响首页
    topNotice.value = null
  }
}

function openNotices() {
  router.push('/m/notices')
}

const list = computed(() => {
  const k = keyword.value.trim()
  const arr = store.filteredTasks
  if (!k) return arr
  return arr.filter((t) => (
    t.title.includes(k) ||
    String(t.category).includes(k) ||
    labelOf(TASK_CATEGORY_LABELS, t.category).includes(k)
  ))
})

/** 后端任务没有 thumb/icon 字段时按品类给线性图标与浅色底 */
const CATEGORY_ICON = {
  fashion: 'g-dress', beauty: 'g-lipstick', accessory: 'g-ring', bag: 'g-bag',
  digital: 'g-watch', shoes: 'g-bag', food: 'i-box', home: 'i-box',
  baby: 'g-dress', sports: 'g-watch', pet: 'g-ring', book: 'i-box',
  appliance: 'g-watch', other: 'i-box',
}

function thumbClass(task) {
  return task.thumb || `th-${(Number(task.id) || 0) % 5 + 1}`
}

function thumbIcon(task) {
  return task.icon || CATEGORY_ICON[task.category] || 'i-box'
}

/** 真实任务无 tags 字段时，用「品类 + 图片数 + 寄样方式」拼一组等价标签 */
function taskTags(task) {
  if (Array.isArray(task.tags) && task.tags.length) return task.tags
  const tags = [labelOf(TASK_CATEGORY_LABELS, task.category, '其他')]
  if (task.image_count) tags.push(`${task.image_count}张图`)
  tags.push(task.type === 'gift' || task.sample_keep ? '样品自留' : '需寄回')
  return tags
}

function applicantCount(task) {
  return task.applicant_count ?? task.applicants ?? 0
}

/** 佣金可能是 "100.00" 这类字符串，去掉无意义的尾随 0 */
function formatPrice(v) {
  const n = Number(v)
  if (!Number.isFinite(n)) return v
  return Number.isInteger(n) ? String(n) : n.toFixed(2).replace(/0+$/, '').replace(/\.$/, '')
}


/** 后端返回 ISO 时间（如 2026-12-31T00:00:00+08:00），列表里只展示日期。 */
function formatDeadline(v) {
  if (!v) return ''
  const d = new Date(v)
  if (Number.isNaN(d.getTime())) return String(v)
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${mm}-${dd} 截止`
}

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

function goDetail(task) {
  router.push(`/m/task/${task.id}`)
}

async function join(task) {
  if (task.applied) {
    toast('你已报名该任务')
    return
  }
  if (task._applying) return
  task._applying = true
  try {
    await store.applyTask(task.id, {})
    task.applied = true
    task.applicant_count = (Number(task.applicant_count) || 0) + 1
    toast('报名成功！等待商家审核')
  } catch (e) {
    const payload = e?.response?.data
    const code = e?.code || payload?.code
    const msg = e?.message || payload?.message || ''
    if (code === 'PROFILE_INCOMPLETE') {
      // 资料不全：跳到资料页，由任务详情页统一做缺失项引导
      toast('请先完善达人资料后再报名')
      router.push(`/m/task/${task.id}`)
    } else if (msg.includes('已报名')) {
      task.applied = true
      toast('你已报名该任务')
    } else {
      toast(msg || '报名失败，请稍后重试')
    }
  } finally {
    task._applying = false
  }
}
</script>

<template>
  <div class="page">
    <!-- 吸顶整体：品牌行 + 搜索 + 分类 + 筛选（下滑固定，无遮挡） -->
    <div class="home-fixed">
      <div class="home-head">
        <div class="brand-row">
          <div class="brand">
            <span class="brand-mark"><svg class="icon"><use href="#i-camera" /></svg></span>星拍
          </div>
          <button class="nav-act" type="button" @click="toast('暂无新消息')">
            <svg class="icon"><use href="#i-bell" /></svg><i class="dot"></i>
          </button>
        </div>

        <div class="search">
          <svg class="icon"><use href="#i-search" /></svg>
          <input v-model="keyword" type="search" placeholder="搜索任务、品类、商家" />
        </div>
      </div>

      <div class="cats" :class="catsExpanded ? 'cats--open' : 'cats--line'">
        <div class="cats-row" :class="{ noscroll: !catsExpanded }">
          <button
            v-for="c in visibleCategories" :key="c" type="button"
            class="cat" :class="{ active: store.category === c }"
            @click="store.setCategory(c)"
          >{{ c }}</button>
        </div>
        <button class="cats-toggle" type="button" @click="toggleCats">
          {{ catsExpanded ? '收起' : '更多' }}
          <svg class="icon chev" :class="{ up: catsExpanded }"><use href="#i-right" /></svg>
        </button>
      </div>

      <div class="filters noscroll">
        <button
          v-for="f in FILTERS" :key="f" type="button"
          class="filter" :class="{ active: store.sort === f }"
          @click="store.setSort(f)"
        >{{ f }}</button>
      </div>
    </div>

    <div class="home-top">
      <button v-if="topNotice" class="notice-bar" type="button" @click="openNotices">
        <span class="notice-tag">公告</span>
        <span class="notice-text">{{ topNotice.title }}</span>
        <svg class="icon notice-arrow"><use href="#i-right" /></svg>
      </button>

      <div class="income">
        <div class="income-main">
          <label>本月预估收益（元）</label>
          <b><em>¥</em>1,280</b>
        </div>
        <div class="income-sep"></div>
        <div class="income-item"><b>12</b><span>本月完成</span></div>
        <div class="income-sep"></div>
        <div class="income-item" @click="router.push('/m/level')">
          <b class="level-link">Lv3</b><span>当前等级 ›</span>
        </div>
      </div>
    </div>

    <div class="sec">可接任务 <span class="more">共 {{ list.length }} 个</span></div>

    <div class="task-list">
      <button v-for="task in list" :key="task.id" type="button" class="task" @click="goDetail(task)">
        <div class="thumb" :class="task.thumb">
          <img v-if="task.cover_url" :src="task.cover_url" :alt="task.title" loading="lazy" />
          <svg v-else><use :href="`#${task.icon}`" /></svg>
          <i class="flag">{{ labelOf(TASK_TYPE_LABELS, task.type) }}</i>
        </div>
        <div class="tinfo">
          <h4>{{ task.title }}</h4>
          <div class="tags">
            <span v-for="(tag, i) in task.tags" :key="tag" class="tag" :class="i === 0 ? 'b' : (tag === '样品自留' ? 'g' : 'gray')">{{ tag }}</span>
          </div>
          <div class="meta">
            <span><svg class="icon"><use href="#i-users" /></svg>{{ applicantCount(task) }}人报名</span>
            <span><svg class="icon"><use href="#i-clock" /></svg>{{ formatDeadline(task.deadline) }}</span>
          </div>
          <div class="tbottom">
            <span class="price"><small>¥</small>{{ task.commission }}</span>
            <span class="join" :class="{ joined: task.applied, busy: task._applying }" @click.stop="join(task)">{{ task._applying ? '提交中' : (task.applied ? '已报名' : '报名') }}</span>
          </div>
        </div>
      </button>
    </div>

    <TabBar />
  </div>
</template>

<style scoped>
.home-fixed { position: sticky; top: 0; z-index: 22; }
.home-head { background: #fff; padding: 10px 14px 10px; }
.home-top { background: #fff; padding: 2px 14px 14px; border-bottom: 1px solid var(--line); }
.brand-row { display: flex; align-items: center; justify-content: space-between; margin-bottom: 11px; }
.brand { display: flex; align-items: center; gap: 7px; font-size: 16px; font-weight: 800; letter-spacing: .3px; }
.brand-mark { width: 25px; height: 25px; border-radius: 7px; background: var(--brand); color: #fff; display: flex; align-items: center; justify-content: center; }
.brand-mark .icon { width: 15px; height: 15px; }
.search { height: 36px; background: #F3F4F7; border-radius: 8px; display: flex; align-items: center; gap: 8px; padding: 0 11px; color: var(--ink-3); font-size: 12px; margin-bottom: 12px; }
.search .icon { width: 16px; height: 16px; }
.search input { flex: 1; min-width: 0; border: none; outline: none; background: transparent; font-size: 12px; color: var(--ink); }
.search input::placeholder { color: var(--ink-3); }
.notice-bar { display: flex; align-items: center; gap: 7px; width: 100%; background: var(--brand-soft); border: none; border-radius: 8px; padding: 8px 10px; margin-bottom: 12px; text-align: left; font-family: inherit; cursor: pointer; }
.notice-tag { flex: none; background: var(--brand); color: #fff; font-size: 9px; font-weight: 700; padding: 2px 6px; border-radius: 4px; }
.notice-text { flex: 1; min-width: 0; font-size: 11px; color: var(--ink-2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.notice-arrow { width: 13px; height: 13px; color: var(--ink-3); flex: none; }
.income { display: flex; align-items: center; background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 11px 13px; margin-bottom: 12px; box-shadow: var(--sh); }
.income-main { flex: 1; }
.income-main label { font-size: 10px; color: var(--ink-3); display: block; }
.income-main b { font-size: 19px; font-weight: 800; color: var(--ink); letter-spacing: -.3px; }
.income-main b em { font-size: 12px; font-style: normal; font-weight: 600; margin-right: 2px; }
.income-sep { width: 1px; height: 30px; background: var(--line); margin: 0 14px; }
.income-item { text-align: center; cursor: pointer; }
.income-item b { font-size: 15px; display: block; font-weight: 700; }
.income-item span { font-size: 9px; color: var(--ink-3); }
.level-link { color: var(--brand); }

.cats { display: flex; align-items: center; background: #fff; border-bottom: 1px solid var(--line); padding-left: 14px; }
.cats-row { display: flex; gap: 18px; flex: 1; min-width: 0; }
.cats--open { flex-wrap: wrap; padding-left: 14px; padding-right: 14px; }
.cats--open .cats-row { flex: 1 1 100%; flex-wrap: wrap; gap: 0 18px; }
.cat { font-size: 12px; color: var(--ink-2); white-space: nowrap; padding: 9px 0 7px; border: none; border-bottom: 2px solid transparent; background: transparent; cursor: pointer; font-weight: 600; font-family: inherit; }
.cat.active { color: var(--brand); border-color: var(--brand); }
.cats-toggle { flex: none; display: inline-flex; align-items: center; gap: 1px; border: none; background: #fff; color: var(--ink-3); font-size: 11px; font-weight: 600; font-family: inherit; padding: 9px 14px 7px 8px; cursor: pointer; }
.cats--open .cats-toggle { margin-left: auto; padding-right: 0; }
.cats-toggle .chev { width: 12px; height: 12px; transform: rotate(90deg); }
.cats-toggle .chev.up { transform: rotate(-90deg); }
.filters { display: flex; gap: 7px; padding: 11px 14px 9px; background: var(--bg); }
.filter { font-size: 11px; padding: 5px 11px; border-radius: 6px; background: #fff; border: 1px solid var(--line); color: var(--ink-2); white-space: nowrap; cursor: pointer; font-weight: 600; font-family: inherit; }
.filter.active { background: var(--brand); color: #fff; border-color: var(--brand); }

.task-list { padding: 4px 14px 14px; display: flex; flex-direction: column; gap: 10px; }
.task { background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 12px; display: flex; gap: 11px; text-align: left; cursor: pointer; box-shadow: var(--sh); font-family: inherit; }
.task:active { background: #FCFCFE; }
.thumb { width: 84px; height: 84px; border-radius: 9px; flex: none; display: flex; align-items: center; justify-content: center; position: relative; overflow: hidden; }
.thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
.thumb svg { width: 46px; height: 46px; stroke: currentColor; fill: none; stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; }
.th-1 { background: #E8EDF9; color: #5672A8; } .th-2 { background: #F9E9E4; color: #C4654A; }
.th-3 { background: #F6E9EE; color: #B96A86; } .th-4 { background: #E6F1EC; color: #4F9073; }
.th-5 { background: #EDEAF8; color: #7B6CB3; }
.thumb .flag { position: absolute; top: 0; left: 0; background: rgba(26,29,41,.78); color: #fff; font-size: 9px; padding: 2px 6px; border-radius: 0 0 6px 0; font-style: normal; }
.tinfo { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.tinfo h4 { font-size: 13px; font-weight: 700; margin: 0 0 6px; line-height: 1.45; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.tinfo .tags { display: flex; gap: 5px; margin-bottom: 6px; flex-wrap: wrap; }
.tinfo .meta { font-size: 10px; color: var(--ink-3); display: flex; gap: 10px; margin-top: auto; }
.tinfo .meta span { display: flex; align-items: center; gap: 3px; }
.tinfo .meta .icon { width: 11px; height: 11px; }
.tbottom { display: flex; align-items: flex-end; justify-content: space-between; margin-top: 6px; }
.price { color: var(--accent); font-weight: 800; font-size: 16px; letter-spacing: -.3px; }
.price small { font-size: 11px; font-weight: 600; }
.join { background: var(--brand); color: #fff; font-size: 11px; font-weight: 700; padding: 6px 12px; border-radius: 7px; }
.join.joined { background: var(--success); }
.join.busy { opacity: .6; pointer-events: none; }
</style>
