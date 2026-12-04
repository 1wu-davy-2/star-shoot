<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import EmptyState from '@/components/EmptyState.vue'
import { communityApi } from '@/api/modules/community'
import { mediaUrl } from '@/api/modules/user'
import { POST_CATEGORY_LABELS, labelOf } from '@/constants/enums'

const route = useRoute()
const router = useRouter()
const postId = route.params.id

const post = ref(null)
const comments = ref([])
const loading = ref(true)
const failed = ref(false)
const commentsLoading = ref(true)

const draft = ref('')
const sending = ref(false)
const replyTo = ref(null) // { id, name }
const inputEl = ref(null)
const viewerUrl = ref('')

const categoryLabel = computed(() => (
  post.value ? labelOf(POST_CATEGORY_LABELS, post.value.category, '') : ''
))

onMounted(() => {
  loadPost()
  loadComments()
})

async function loadPost() {
  loading.value = true
  failed.value = false
  try {
    post.value = await communityApi.getPostDetail(postId)
  } catch (e) {
    failed.value = true
    post.value = null
  } finally {
    loading.value = false
  }
}

async function loadComments() {
  commentsLoading.value = true
  try {
    const data = await communityApi.getComments(postId)
    const items = Array.isArray(data) ? data : (data?.items || data?.results || [])
    comments.value = items
  } catch (e) {
    comments.value = []
  } finally {
    commentsLoading.value = false
  }
}

function toast(message) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: message }))
}

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push('/m/community')
}

/** 图片兼容字符串 URL / 对象 / 相对路径 */
function imageUrls(list) {
  if (!Array.isArray(list)) return []
  return list
    .map((img) => (typeof img === 'string' ? img : (img?.url || img?.image_url || '')))
    .filter(Boolean)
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
  return `${d.getMonth() + 1}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

function avatarOf(name) {
  return (name || '星').slice(0, 1)
}

/** 作者头像（后端 user_avatar，无则回退首字色块） */
const avatarUrl = computed(() => mediaUrl(post.value?.user_avatar || ''))

/** 等级分档配色，与社区列表 / 我的页一致 */
function levelTier(level) {
  const lv = Number(level) || 1
  if (lv >= 9) return 'tier-crown'
  if (lv >= 7) return 'tier-diamond'
  if (lv >= 5) return 'tier-gold'
  if (lv >= 3) return 'tier-silver'
  return 'tier-bronze'
}

/** 点作者头像 / 昵称 → 用户主页 */
function openAuthor() {
  const uid = post.value?.user_id
  if (!uid) {
    toast('该用户暂不支持查看')
    return
  }
  router.push(`/m/user/${uid}`)
}

async function toggleLike() {
  if (!post.value) return
  const liked = !post.value.is_liked
  post.value.is_liked = liked
  post.value.like_count = (post.value.like_count || 0) + (liked ? 1 : -1)
  try {
    const res = await communityApi.likePost(postId)
    if (res && typeof res.liked === 'boolean') post.value.is_liked = res.liked
    if (res && typeof res.like_count === 'number') post.value.like_count = res.like_count
  } catch (e) {
    post.value.is_liked = !liked
    post.value.like_count = (post.value.like_count || 0) + (liked ? -1 : 1)
    toast(e?.message || '操作失败，请稍后重试')
  }
}

async function startReply(comment) {
  replyTo.value = { id: comment.id, name: comment.user_name || '用户' }
  await nextTick()
  inputEl.value?.focus()
}

function cancelReply() {
  replyTo.value = null
}

/** 新增评论就地插入，避免整页刷新 */
function appendComment(created, text) {
  const base = created && created.id
    ? created
    : { id: `local-${Date.now()}`, user_name: '我', content: text, created_at: new Date().toISOString(), replies: [] }
  if (base.parent_id) {
    const parent = comments.value.find((c) => c.id === base.parent_id)
    if (parent) {
      parent.replies = [...(parent.replies || []), base]
      return
    }
  }
  comments.value = [...comments.value, { ...base, replies: base.replies || [] }]
}

async function send() {
  const text = draft.value.trim()
  if (!text || sending.value) return
  sending.value = true
  try {
    const payload = { content: text }
    if (replyTo.value) payload.parent_id = replyTo.value.id
    const created = await communityApi.commentPost(postId, payload)
    appendComment(created, text)
    if (post.value) post.value.comment_count = (post.value.comment_count || 0) + 1
    draft.value = ''
    replyTo.value = null
    toast('评论已发布')
  } catch (e) {
    toast(e?.message || '评论失败，请稍后重试')
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div class="page page--plain detail">
    <div class="nav">
      <button class="nav-back" type="button" @click="goBack"><svg class="icon"><use href="#i-back" /></svg></button>
      <div class="nav-title">帖子详情</div>
    </div>

    <div v-if="loading" class="skeleton">
      <div class="sk-card">
        <i class="sk-line w40"></i>
        <i class="sk-line w90"></i>
        <i class="sk-line w70"></i>
      </div>
    </div>

    <EmptyState
      v-else-if="failed || !post"
      icon="i-help"
      title="帖子不存在或已删除"
      description="可能已被作者删除，或暂时无法访问"
    >
      <button class="btn btn-ghost btn-sm retry" type="button" @click="loadPost">重新加载</button>
    </EmptyState>

    <template v-else>
      <article class="post">
        <div class="post-head">
          <button
            class="post-av" type="button"
            :style="avatarUrl ? {} : { background: 'var(--brand-soft)' }"
            :title="`查看 ${post.user_name || '作者'} 的主页`"
            @click="openAuthor"
          >
            <img v-if="avatarUrl" :src="avatarUrl" :alt="post.user_name" />
            <template v-else>{{ avatarOf(post.user_name) }}</template>
          </button>
          <div class="who">
            <div class="who-top">
              <b @click="openAuthor">{{ post.user_name || '星拍用户' }}</b>
              <span v-if="post.user_level" class="who-level" :class="levelTier(post.user_level)">Lv{{ post.user_level }}</span>
            </div>
            <span>
              <template v-if="categoryLabel">{{ categoryLabel }} · </template>{{ formatTime(post.created_at) }}
              <i v-if="post.is_auto" class="auto-tag">接单后自动发布</i>
            </span>
          </div>
        </div>

        <h1 v-if="post.title" class="post-title">{{ post.title }}</h1>
        <p class="post-text">{{ post.content }}</p>

        <div v-if="imageUrls(post.images).length" class="grid" :class="`grid-${Math.min(imageUrls(post.images).length, 3)}`">
          <button
            v-for="(url, i) in imageUrls(post.images)" :key="url + i" type="button"
            class="cell" @click="viewerUrl = url"
          >
            <img :src="url" alt="帖子图片" loading="lazy" />
          </button>
        </div>

        <div class="acts">
          <button class="act" :class="{ liked: post.is_liked }" type="button" @click="toggleLike">
            <svg class="icon"><use href="#i-heart" /></svg>{{ post.like_count || 0 }}
          </button>
          <span class="act stat"><svg class="icon"><use href="#i-chat" /></svg>{{ post.comment_count || 0 }}</span>
        </div>
      </article>

      <section class="cmt-sec">
        <div class="cmt-title">评论 <span>{{ comments.length }}</span></div>

        <div v-if="commentsLoading" class="cmt-loading">评论加载中…</div>

        <p v-else-if="!comments.length" class="cmt-empty">还没有评论，来说第一句吧</p>

        <div v-else class="cmt-list">
          <div v-for="c in comments" :key="c.id" class="cmt">
            <div class="cmt-av">{{ avatarOf(c.user_name) }}</div>
            <div class="cmt-body">
              <div class="cmt-meta"><b>{{ c.user_name || '用户' }}</b><span>{{ formatTime(c.created_at) }}</span></div>
              <p class="cmt-text">{{ c.content }}</p>
              <button class="cmt-reply" type="button" @click="startReply(c)">回复</button>

              <div v-if="(c.replies || []).length" class="replies">
                <div v-for="r in c.replies" :key="r.id" class="reply">
                  <b>{{ r.user_name || '用户' }}</b>
                  <template v-if="r.parent_id && r.parent_id !== c.id"> 回复 </template>
                  <span class="reply-text">{{ r.content }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </template>

    <div v-if="!loading && post" class="cmt-bar">
      <div v-if="replyTo" class="replying">
        回复 @{{ replyTo.name }}
        <button type="button" @click="cancelReply"><svg class="icon"><use href="#i-plus" /></svg></button>
      </div>
      <div class="cmt-input">
        <input
          ref="inputEl" v-model="draft" type="text" maxlength="300"
          :placeholder="replyTo ? `回复 @${replyTo.name}` : '说点什么…'"
          @keyup.enter="send"
        />
        <button class="send" type="button" :disabled="!draft.trim() || sending" @click="send">
          {{ sending ? '发送中' : '发送' }}
        </button>
      </div>
    </div>

    <div v-if="viewerUrl" class="viewer" @click="viewerUrl = ''">
      <img :src="viewerUrl" alt="图片预览" />
    </div>
  </div>
</template>

<style scoped>
.detail { padding-bottom: 76px; }
.post { background: #fff; padding: 14px; border-bottom: 1px solid var(--line); }
.post-head { display: flex; align-items: center; gap: 9px; margin-bottom: 10px; }
.post-av { width: 34px; height: 34px; border-radius: 9px; background: var(--brand-soft); color: var(--brand); display: flex; align-items: center; justify-content: center; font-size: 14px; font-weight: 700; flex: none; border: none; padding: 0; overflow: hidden; cursor: pointer; font-family: inherit; }
.post-av img { width: 100%; height: 100%; object-fit: cover; display: block; }
.post-av:active { opacity: .7; }
.who-top { display: flex; align-items: center; gap: 6px; }
.who-top b { cursor: pointer; }
.who-top b:active { opacity: .6; }
.who-level { font-size: 9px; font-weight: 700; padding: 1px 5px; border-radius: 4px; flex: none; line-height: 1.5; }
.who-level.tier-bronze { background: #F0F1F3; color: #6B7280; }
.who-level.tier-silver { background: #EEF2FF; color: #4F46C7; }
.who-level.tier-gold { background: #FFF7E6; color: #B45309; }
.who-level.tier-diamond { background: #F3EEFF; color: #6D28D9; }
.who-level.tier-crown { background: linear-gradient(135deg, #6D5CE7, #A855F7); color: #fff; }
.who b { font-size: 13px; display: block; }
.who span { font-size: 10px; color: var(--ink-3); }
.auto-tag { background: var(--success-soft); color: var(--success); font-size: 9px; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-style: normal; margin-left: 5px; }
.post-title { font-size: 15px; font-weight: 800; line-height: 1.5; margin-bottom: 8px; }
.post-text { font-size: 13px; line-height: 1.8; color: var(--ink-2); white-space: pre-wrap; word-break: break-word; }

.grid { display: grid; gap: 5px; margin-top: 11px; }
.grid-1 { grid-template-columns: 1fr; }
.grid-1 .cell { aspect-ratio: 4 / 3; }
.grid-2 { grid-template-columns: repeat(2, 1fr); }
.grid-3 { grid-template-columns: repeat(3, 1fr); }
.grid-2 .cell, .grid-3 .cell { aspect-ratio: 1; }
.cell { border: none; padding: 0; border-radius: 8px; overflow: hidden; background: var(--bg); cursor: pointer; }
.cell img { width: 100%; height: 100%; object-fit: cover; display: block; }

.acts { display: flex; align-items: center; gap: 18px; margin-top: 13px; padding-top: 11px; border-top: 1px solid var(--line); }
.act { display: inline-flex; align-items: center; gap: 4px; border: none; background: transparent; padding: 0; font-size: 11px; color: var(--ink-3); font-family: inherit; font-weight: 600; cursor: pointer; }
.act .icon { width: 15px; height: 15px; }
.act.liked { color: var(--accent); }

.cmt-sec { background: #fff; margin-top: 8px; padding: 14px; min-height: 120px; }
.cmt-title { font-size: 13px; font-weight: 700; margin-bottom: 12px; }
.cmt-title span { color: var(--ink-3); font-weight: 600; font-size: 11px; }
.cmt-loading, .cmt-empty { font-size: 11px; color: var(--ink-3); text-align: center; padding: 20px 0; }
.cmt-list { display: flex; flex-direction: column; gap: 14px; }
.cmt { display: flex; gap: 9px; }
.cmt-av { width: 28px; height: 28px; border-radius: 8px; background: var(--bg); color: var(--ink-2); display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; flex: none; }
.cmt-body { flex: 1; min-width: 0; }
.cmt-meta { display: flex; align-items: baseline; gap: 7px; }
.cmt-meta b { font-size: 11px; }
.cmt-meta span { font-size: 9px; color: var(--ink-3); }
.cmt-text { font-size: 12px; line-height: 1.7; color: var(--ink-2); margin: 3px 0 0; white-space: pre-wrap; word-break: break-word; }
.cmt-reply { border: none; background: transparent; padding: 0; font-size: 10px; color: var(--ink-3); font-family: inherit; margin-top: 5px; cursor: pointer; }
.replies { margin-top: 8px; background: var(--bg); border-radius: 8px; padding: 8px 10px; display: flex; flex-direction: column; gap: 6px; }
.reply { font-size: 11px; line-height: 1.6; color: var(--ink-2); word-break: break-word; }
.reply b { font-weight: 700; color: var(--ink); margin-right: 4px; }
.reply-text { color: var(--ink-2); }

.cmt-bar { position: fixed; bottom: 0; left: 50%; transform: translateX(-50%); width: 100%; max-width: 390px; background: #fff; border-top: 1px solid var(--line); padding: 9px 12px 11px; z-index: 20; }
.replying { display: flex; align-items: center; gap: 6px; font-size: 10px; color: var(--ink-3); margin-bottom: 6px; }
.replying button { border: none; background: var(--bg); width: 18px; height: 18px; border-radius: 5px; display: flex; align-items: center; justify-content: center; color: var(--ink-3); transform: rotate(45deg); padding: 0; }
.replying .icon { width: 11px; height: 11px; }
.cmt-input { display: flex; align-items: center; gap: 8px; }
.cmt-input input { flex: 1; min-width: 0; height: 36px; border: 1px solid var(--line); border-radius: 9px; padding: 0 11px; font-size: 12px; background: var(--bg); outline: none; }
.cmt-input input:focus { border-color: var(--brand); background: #fff; }
.send { border: none; background: var(--brand); color: #fff; font-size: 11px; font-weight: 700; padding: 9px 14px; border-radius: 9px; flex: none; font-family: inherit; cursor: pointer; }
.send[disabled] { opacity: .45; cursor: not-allowed; }

.viewer { position: fixed; inset: 0; background: rgba(16, 18, 26, .92); z-index: 60; display: flex; align-items: center; justify-content: center; padding: 16px; }
.viewer img { max-width: 100%; max-height: 100%; object-fit: contain; border-radius: 6px; }

.skeleton { padding: 12px 14px; }
.sk-card { background: #fff; border: 1px solid var(--line-soft); border-radius: 11px; padding: 13px; display: flex; flex-direction: column; gap: 9px; }
.sk-line { height: 9px; border-radius: 5px; background: #EFF0F4; display: block; }
.sk-line.w40 { width: 40%; } .sk-line.w70 { width: 70%; } .sk-line.w90 { width: 90%; }
.retry { margin-top: 12px; }
</style>
