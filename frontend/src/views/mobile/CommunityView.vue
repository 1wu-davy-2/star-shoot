<script setup>
import TabBar from '@/components/TabBar.vue'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import EmptyState from '@/components/EmptyState.vue'
import { communityApi } from '@/api/modules/community'
import { chatApi } from '@/api/modules/chat'
import { useUserStore } from '@/stores/user'
import { mediaUrl } from '@/api/modules/user'
import { POST_CATEGORY_LABELS, labelOf } from '@/constants/enums'

const router = useRouter()
const user = useUserStore()

// 频道取后端 POST_CATEGORY 枚举值，展示文案走映射；推荐不带 category 参数
const CHANNELS = [
  { value: 'recommend', label: '推荐' },
  { value: 'fashion', label: '服饰圈' },
  { value: 'beauty', label: '美妆圈' },
  { value: 'accessory', label: '饰品圈' },
  { value: 'experience', label: '经验分享' },
]
const activeChannel = ref('recommend')

const AVATAR_BG = ['#F3E4E8', '#E4EDF8', '#EDEAF8', '#E6F1EC', '#F9E9E4']
const CATEGORY_ICON = {
  fashion: 'g-dress', beauty: 'g-lipstick', accessory: 'g-ring',
  bag: 'g-bag', digital: 'g-watch', experience: 'g-ring',
}

// 后端未就绪时的演示数据（demo 标记的帖子点赞只做本地切换）
const DEMO_POSTS = [
  {
    id: 1, demo: true, name: '樱桃小丸子', avatar: '樱', avatarBg: '#F3E4E8', time: '10 分钟前', level: 'Lv3', auto: true, category: 'fashion',
    content: '这次的碎花裙实物比图片还好看！面料很透气，上身很显瘦，商家小姐姐人也超好，验货录像一发就确认了。真心推荐这个商家～',
    images: [{ thumb: 'th-1', icon: 'g-dress' }, { thumb: 'th-1', icon: 'g-dress' }, { thumb: 'th-5', icon: 'g-bag' }],
    like_count: 128, comment_count: 24, is_liked: false, source: '来自「蓝色碎花连衣裙」',
  },
  {
    id: 2, demo: true, name: '春日桃花', avatar: '桃', avatarBg: '#E4EDF8', time: '1 小时前', level: 'Lv5', auto: true, category: 'beauty',
    content: '哑光口红的颜色真的很日常，薄涂厚涂都好看。拍摄过程很顺利，佣金到账也快，已经第二次合作啦！',
    images: [{ thumb: 'th-2', icon: 'g-lipstick' }, { thumb: 'th-2', icon: 'g-lipstick' }],
    like_count: 86, comment_count: 12, is_liked: false, source: '来自「复古口红套装」',
  },
  {
    id: 3, demo: true, name: '烟雨楼台', avatar: '烟', avatarBg: '#EDEAF8', time: '3 小时前', level: 'Lv4', auto: false, category: 'experience',
    content: '分享一个平铺拍摄小技巧：饰品类用白色背景布 + 侧光，金属反光会特别好看。大家接单前记得先试光～',
    images: [{ thumb: 'th-3', icon: 'g-ring' }, { thumb: 'th-3', icon: 'g-ring' }, { thumb: 'th-4', icon: 'g-watch' }],
    like_count: 215, comment_count: 39, is_liked: false, source: '经验分享',
  },
  {
    id: 4, demo: true, name: '奶油小蛋糕', avatar: '奶', avatarBg: '#E6F1EC', time: '昨天', level: 'Lv7', auto: true, category: 'fashion',
    content: '托特包容量真的很大，通勤完全够用。这次是赠拍，样品直接留下了，性价比很高的一次合作。',
    images: [{ thumb: 'th-5', icon: 'g-bag' }],
    like_count: 64, comment_count: 8, is_liked: false, source: '来自「亚麻托特包」',
  },
]

const posts = ref([])
const loading = ref(true)
const chattingId = ref(null)
const myUserId = computed(() => user.profile?.id || null)

const visiblePosts = computed(() => (
  activeChannel.value === 'recommend'
    ? posts.value
    : posts.value.filter((p) => p.category === activeChannel.value)
))

/** 后端帖子 → 展示模型（图片兼容字符串 URL 与对象两种结构） */
function normalizePost(raw, index) {
  const name = raw.user_name || '星拍用户'
  const imgs = Array.isArray(raw.images) ? raw.images : []
  return {
    id: raw.id,
    demo: false,
    name,
    userId: raw.user_id || null,
    avatarUrl: mediaUrl(raw.user_avatar || ''),
    avatar: name.slice(0, 1),
    avatarBg: AVATAR_BG[index % AVATAR_BG.length],
    level: raw.user_level ? `Lv${raw.user_level}` : '',
    levelName: raw.user_level_name || '',
    auto: !!raw.is_auto,
    category: raw.category,
    content: raw.content || raw.title || '',
    icon: CATEGORY_ICON[raw.category] || 'g-dress',
    images: imgs
      .map((img) => (typeof img === 'string' ? { url: img } : { url: img?.url || img?.image_url || '' }))
      .filter((img) => img.url),
    like_count: raw.like_count || 0,
    comment_count: raw.comment_count || 0,
    is_liked: !!raw.is_liked,
    time: formatTime(raw.created_at),
    source: raw.order_id ? '来自关联订单' : (raw.category_display || labelOf(POST_CATEGORY_LABELS, raw.category, '')),
  }
}

function formatTime(v) {
  if (!v) return ''
  const d = new Date(v)
  if (Number.isNaN(d.getTime())) return String(v)
  const diff = Date.now() - d.getTime()
  if (diff < 60 * 1000) return '刚刚'
  if (diff < 60 * 60 * 1000) return `${Math.floor(diff / 60000)} 分钟前`
  if (diff < 24 * 60 * 60 * 1000) return `${Math.floor(diff / 3600000)} 小时前`
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getMonth() + 1}-${p(d.getDate())}`
}

async function loadPosts() {
  loading.value = true
  try {
    const params = { page_size: 20 }
    if (activeChannel.value !== 'recommend') params.category = activeChannel.value
    const data = await communityApi.getPosts(params)
    const items = Array.isArray(data) ? data : (data?.items || data?.results || [])
    posts.value = items.length ? items.map(normalizePost) : DEMO_POSTS
  } catch (e) {
    // 接口未就绪/失败：回落演示数据，保证页面可看
    posts.value = DEMO_POSTS
  } finally {
    loading.value = false
  }
}

onMounted(loadPosts)

function switchChannel(value) {
  if (activeChannel.value === value) return
  activeChannel.value = value
  loadPosts()
}

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

function openDetail(post) {
  router.push(`/m/community/${post.id}`)
}

/** 等级分档，与「我的」页勋章配色保持一致 */
function levelTier(level) {
  const lv = Number(String(level).replace(/[^\d]/g, '')) || 1
  if (lv >= 9) return 'tier-crown'
  if (lv >= 7) return 'tier-diamond'
  if (lv >= 5) return 'tier-gold'
  if (lv >= 3) return 'tier-silver'
  return 'tier-bronze'
}

/** 点头像 / 昵称 → 查看该用户公开主页 */
function openUserProfile(post) {
  if (!post.userId) {
    toast('该用户暂不支持查看')
    return
  }
  router.push(`/m/user/${post.userId}`)
}

/**
 * 点头像聊天：与帖子作者开启（或复用）会话后进入聊天页。
 * 自己的帖子不提供入口；后端没有 user_id 时提示无法发起。
 */
async function chatWithAuthor(post) {
  if (!post.userId) {
    toast('该用户暂不支持私信')
    return
  }
  if (post.userId === myUserId.value) {
    toast('这是你自己的帖子')
    return
  }
  if (chattingId.value === post.id) return
  chattingId.value = post.id
  try {
    const conv = await chatApi.openConversation({ peer_id: post.userId })
    router.push(`/m/chat/${conv.id}`)
  } catch (e) {
    toast(e?.message || '发起聊天失败，请稍后重试')
  } finally {
    chattingId.value = null
  }
}

async function toggleLike(post) {
  const liked = !post.is_liked
  post.is_liked = liked
  post.like_count += liked ? 1 : -1
  if (post.demo) return

  try {
    const res = await communityApi.likePost(post.id)
    if (res && typeof res.liked === 'boolean') post.is_liked = res.liked
    if (res && typeof res.like_count === 'number') post.like_count = res.like_count
  } catch (e) {
    // 失败回滚，避免点赞数虚高
    post.is_liked = !liked
    post.like_count += liked ? -1 : 1
    toast(e?.message || '操作失败，请稍后重试')
  }
}
</script>

<template>
  <div class="page">
    <div class="nav">
      <div class="nav-title">接单社区</div>
      <button class="nav-act" type="button" @click="toast('发帖功能即将开放')"><svg class="icon"><use href="#i-plus" /></svg></button>
    </div>

    <div class="comm-tabs noscroll">
      <button
        v-for="c in CHANNELS" :key="c.value" type="button"
        :class="{ active: activeChannel === c.value }"
        @click="switchChannel(c.value)"
      >{{ c.label }}</button>
    </div>

    <div v-if="loading" class="posts">
      <div v-for="i in 2" :key="i" class="sk-card">
        <i class="sk-line w40"></i>
        <i class="sk-line w90"></i>
        <i class="sk-line w70"></i>
      </div>
    </div>

    <EmptyState
      v-else-if="!visiblePosts.length"
      icon="i-users"
      title="暂无内容"
      description="换个频道看看，或稍后再来"
    />

    <div v-else class="posts">
      <article v-for="post in visiblePosts" :key="post.id" class="post" @click="openDetail(post)">
        <div class="post-head">
          <button
            class="post-av" type="button"
            :class="{ busy: chattingId === post.id, self: post.userId && post.userId === myUserId }"
            :style="post.avatarUrl ? {} : { background: post.avatarBg }"
            :title="`查看 ${post.name} 的主页`"
            @click.stop="openUserProfile(post)"
          >
            <img v-if="post.avatarUrl" :src="post.avatarUrl" :alt="post.name" loading="lazy" />
            <template v-else>{{ post.avatar }}</template>
          </button>
          <div class="post-meta">
            <div class="pm-top">
              <b class="pm-name" @click.stop="openUserProfile(post)">{{ post.name }}</b>
              <span v-if="post.level" class="pm-level" :class="levelTier(post.level)">{{ post.level }}</span>
            </div>
            <span class="pm-sub">{{ labelOf(POST_CATEGORY_LABELS, post.category) }}<template v-if="post.time"> · {{ post.time }}</template><template v-if="post.auto"> · 接单后自动发布</template></span>
          </div>
        </div>
        <p>{{ post.content }}</p>
        <div v-if="post.images.length" class="post-imgs">
          <div v-for="(img, i) in post.images" :key="i" class="post-img" :class="img.thumb">
            <img v-if="img.url" :src="img.url" alt="帖子图片" loading="lazy" />
            <svg v-else><use :href="`#${img.icon}`" /></svg>
          </div>
        </div>
        <div class="post-foot">
          <span :class="{ liked: post.is_liked }" @click.stop="toggleLike(post)">
            <svg class="icon"><use href="#i-heart" /></svg>{{ post.like_count }}
          </span>
          <span @click.stop="openDetail(post)"><svg class="icon"><use href="#i-chat" /></svg>{{ post.comment_count }}</span>
          <span class="source">{{ post.source }}</span>
        </div>
      </article>
    </div>

    <TabBar />
  </div>
</template>

<style scoped>
.comm-tabs { display: flex; gap: 18px; padding: 0 14px; background: #fff; border-bottom: 1px solid var(--line); position: sticky; top: 50px; z-index: 14; }
.comm-tabs button { font-size: 12px; color: var(--ink-3); padding: 12px 0 10px; border: none; border-bottom: 2px solid transparent; background: transparent; white-space: nowrap; cursor: pointer; font-weight: 600; font-family: inherit; }
.comm-tabs button.active { color: var(--brand); border-color: var(--brand); }
.posts { padding: 12px 14px; display: flex; flex-direction: column; gap: 10px; }
.post { background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 13px; box-shadow: var(--sh); cursor: pointer; }
.post:active { background: #FCFCFE; }
.post-head { display: flex; align-items: center; gap: 9px; margin-bottom: 9px; }
.post-av {
  width: 32px; height: 32px; border-radius: 9px; display: flex; align-items: center;
  justify-content: center; font-size: 14px; font-weight: 700; flex: none; color: var(--ink-2);
  border: none; padding: 0; cursor: pointer; transition: transform .12s, opacity .12s;
  font-family: inherit; overflow: hidden;
}
.post-av img { width: 100%; height: 100%; object-fit: cover; display: block; }
.post-av:active { transform: scale(.92); }
.post-av.busy { opacity: .5; pointer-events: none; }

.post-meta { flex: 1; min-width: 0; }
.pm-top { display: flex; align-items: center; gap: 6px; }
.pm-name { font-size: 12px; font-weight: 700; cursor: pointer; }
.pm-name:active { opacity: .6; }
.pm-level {
  font-size: 9px; font-weight: 700; padding: 1px 5px; border-radius: 4px; flex: none;
  line-height: 1.5;
}
.pm-level.tier-bronze { background: #F0F1F3; color: #6B7280; }
.pm-level.tier-silver { background: #EEF2FF; color: #4F46C7; }
.pm-level.tier-gold { background: #FFF7E6; color: #B45309; }
.pm-level.tier-diamond { background: #F3EEFF; color: #6D28D9; }
.pm-level.tier-crown { background: linear-gradient(135deg, #6D5CE7, #A855F7); color: #fff; }
.pm-sub { font-size: 9px; color: var(--ink-3); display: block; margin-top: 2px; }
.post-head b { font-size: 12px; display: block; }
.post-head span { font-size: 9px; color: var(--ink-3); }
.post p { font-size: 12px; line-height: 1.65; margin: 0 0 9px; color: var(--ink-2); white-space: pre-wrap; word-break: break-word; }
.post-imgs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 5px; margin-bottom: 9px; }
.post-img { height: 78px; border-radius: 7px; display: flex; align-items: center; justify-content: center; overflow: hidden; }
.post-img img { width: 100%; height: 100%; object-fit: cover; }
.post-img svg { width: 36px; height: 36px; stroke: currentColor; fill: none; stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; }
.th-1 { background: #E8EDF9; color: #5672A8; } .th-2 { background: #F9E9E4; color: #C4654A; }
.th-3 { background: #F6E9EE; color: #B96A86; } .th-4 { background: #E6F1EC; color: #4F9073; }
.th-5 { background: #EDEAF8; color: #7B6CB3; }
.post-foot { display: flex; align-items: center; gap: 16px; font-size: 10px; color: var(--ink-3); border-top: 1px solid var(--line); padding-top: 9px; }
.post-foot span { display: flex; align-items: center; gap: 4px; cursor: pointer; }
.post-foot span.liked { color: var(--accent); }
.post-foot .icon { width: 13px; height: 13px; }
.post-foot .source { margin-left: auto; cursor: default; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.auto-tag { background: var(--success-soft); color: var(--success); font-size: 9px; padding: 2px 6px; border-radius: 4px; font-weight: 700; margin-left: 6px; }
.sk-card { background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 13px; display: flex; flex-direction: column; gap: 9px; }
.sk-line { height: 9px; border-radius: 5px; background: #EFF0F4; display: block; }
.sk-line.w40 { width: 40%; } .sk-line.w70 { width: 70%; } .sk-line.w90 { width: 90%; }
</style>
