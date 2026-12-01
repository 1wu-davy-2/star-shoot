<script setup>
/**
 * 商家端 · 发布任务（含拍摄交付要求）
 * UploadAsset 复用 /tasks/uploads，kind=reference 用于参考样式图。
 */
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { tasksApi } from '@/api/modules/tasks'
import { TASK_CATEGORY_LABELS } from '@/constants/enums'

const router = useRouter()
const emit = defineEmits(['close'])

const form = ref({
  title: '',
  category: 'fashion',
  type: 'ship',
  commission: '',
  quantity: 1,
  deadline: '',
  requirement: '',
  images: [],
  min_photos: 3,
  require_video: false,
  reference_images: [],
  reference_links: [],
})
const uploading = ref(false)
const submitting = ref(false)
const newLink = ref({ platform: '', url: '' })

const categories = computed(() =>
  Object.entries(TASK_CATEGORY_LABELS).map(([value, label]) => ({ value, label })),
)

function toast(m) {
  window.dispatchEvent(new CustomEvent('app:toast', { detail: m }))
}

function defaultDeadline() {
  const d = new Date(Date.now() + 7 * 24 * 3600 * 1000)
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}
form.value.deadline = defaultDeadline()

async function upload(kind, event) {
  const files = Array.from(event.target.files || [])
  event.target.value = ''
  if (!files.length) return
  uploading.value = true
  for (const file of files) {
    try {
      const d = await tasksApi.uploadAsset(file, kind)
      const asset = d?.data || d
      if (kind === 'reference') {
        form.value.reference_images.push({ id: asset.id, url: asset.url, type: asset.type })
      } else {
        form.value.images.push({ id: asset.id, url: asset.url, type: asset.type })
      }
    } catch (e) {
      toast(`${file.name}：${e?.message || '上传失败'}`)
    }
  }
  uploading.value = false
}

function removeAsset(kind, index) {
  const key = kind === 'reference' ? 'reference_images' : 'images'
  form.value[key].splice(index, 1)
}

function addLink() {
  const platform = newLink.value.platform.trim()
  let url = newLink.value.url.trim()
  if (!platform || !url) { toast('请填写平台名称与链接'); return }
  if (!/^https?:\/\//.test(url)) url = `https://${url}`
  form.value.reference_links.push({ platform, url })
  newLink.value = { platform: '', url: '' }
}

function removeLink(i) {
  form.value.reference_links.splice(i, 1)
}

async function submit() {
  const f = form.value
  if (!f.title.trim()) { toast('请填写任务标题'); return }
  if (!f.commission || Number(f.commission) <= 0) { toast('请填写有效佣金'); return }
  if (!f.deadline) { toast('请选择报名截止时间'); return }
  submitting.value = true
  try {
    await tasksApi.createTask({
      title: f.title.trim(),
      category: f.category,
      type: f.type,
      commission: Number(f.commission),
      quantity: Number(f.quantity),
      deadline: new Date(f.deadline).toISOString(),
      requirement: f.requirement.trim(),
      images: f.images,
      min_photos: Number(f.min_photos),
      require_video: f.require_video,
      reference_images: f.reference_images,
      reference_links: f.reference_links,
    })
    toast('任务已提交，等待平台审核')
    emit('close')
  } catch (e) {
    toast(e?.message || '发布失败，请重试')
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="publish">
    <div class="page-head">
      <div><h1>发布任务</h1><p>填写任务信息与拍摄交付要求，提交后由平台审核</p></div>
      <button class="btn btn-outline" type="button" @click="emit('close')">返回概览</button>
    </div>

    <div class="layout">
      <div class="main-col">
        <section class="card pad">
          <h3 class="panel-title">基本信息</h3>
          <div class="form-grid">
            <label class="field full"><span>任务标题 *</span>
              <input v-model="form.title" type="text" placeholder="如：珍珠耳环 · 平铺特写种草" />
            </label>
            <label class="field"><span>商品类目</span>
              <select v-model="form.category">
                <option v-for="c in categories" :key="c.value" :value="c.value">{{ c.label }}</option>
              </select>
            </label>
            <label class="field"><span>任务类型</span>
              <select v-model="form.type">
                <option value="ship">寄拍（需寄回）</option>
                <option value="gift">赠拍（样品自留）</option>
              </select>
            </label>
            <label class="field"><span>佣金（元）*</span>
              <input v-model="form.commission" type="number" min="1" step="0.01" placeholder="100" />
            </label>
            <label class="field"><span>招募人数</span>
              <input v-model.number="form.quantity" type="number" min="1" max="50" />
            </label>
            <label class="field"><span>报名截止时间 *</span>
              <input v-model="form.deadline" type="datetime-local" />
            </label>
            <label class="field full"><span>任务要求 / 拍摄说明</span>
              <textarea v-model="form.requirement" rows="4" placeholder="如：自然光拍摄，图片清晰，突出产品细节…" />
            </label>
          </div>
        </section>

        <section class="card pad">
          <h3 class="panel-title">任务主图</h3>
          <label class="dropzone">
            <input type="file" accept="image/*" multiple :disabled="uploading" @change="upload('product', $event)" />
            <svg class="icon"><use href="#i-camera" /></svg>
            {{ uploading ? '上传中…' : '点击上传任务主图（可多张）' }}
          </label>
          <div class="thumbs">
            <div v-for="(img, i) in form.images" :key="i" class="thumb-item">
              <img :src="img.url" :alt="`主图 ${i + 1}`" />
              <button type="button" @click="removeAsset('product', i)">×</button>
            </div>
          </div>
        </section>

        <section class="card pad">
          <h3 class="panel-title">拍摄参考样式图</h3>
          <p class="tip">上传你认为合格的参考图，达人可在任务详情中点击放大查看。</p>
          <label class="dropzone ref">
            <input type="file" accept="image/*" multiple :disabled="uploading" @change="upload('reference', $event)" />
            <svg class="icon"><use href="#i-camera" /></svg>
            {{ uploading ? '上传中…' : '上传参考样式图' }}
          </label>
          <div class="thumbs">
            <div v-for="(img, i) in form.reference_images" :key="i" class="thumb-item">
              <img :src="img.url" :alt="`参考图 ${i + 1}`" />
              <button type="button" @click="removeAsset('reference', i)">×</button>
            </div>
          </div>

          <h3 class="panel-title links-title">参考平台链接</h3>
          <p class="tip">例如小红书/抖音的参考笔记，达人可点击跳转或复制链接到对应平台查看。</p>
          <div class="link-form">
            <input v-model="newLink.platform" type="text" placeholder="平台名称，如 小红书" />
            <input v-model="newLink.url" type="text" placeholder="粘贴链接 https://…" />
            <button class="btn btn-outline" type="button" @click="addLink">添加</button>
          </div>
          <div class="link-list">
            <div v-for="(l, i) in form.reference_links" :key="i" class="link-item">
              <a :href="l.url" target="_blank" rel="noopener noreferrer">{{ l.platform }} · {{ l.url.slice(0, 48) }}…</a>
              <button type="button" @click="removeLink(i)">删除</button>
            </div>
          </div>
        </section>
      </div>

      <aside class="side-col">
        <section class="card pad sticky">
          <h3 class="panel-title">交付要求</h3>
          <label class="field"><span>最少返图数量（张）*</span>
            <input v-model.number="form.min_photos" type="number" min="1" max="20" />
          </label>
          <label class="switch-row">
            <div><b>需要提交视频</b><small>开启后达人必须上传至少 1 个视频</small></div>
            <input v-model="form.require_video" type="checkbox" />
          </label>
          <div class="summary">
            <div><span>主图</span><b>{{ form.images.length }} 张</b></div>
            <div><span>参考图</span><b>{{ form.reference_images.length }} 张</b></div>
            <div><span>参考链接</span><b>{{ form.reference_links.length }} 个</b></div>
            <div><span>返图要求</span><b>{{ form.min_photos }} 张{{ form.require_video ? ' + 视频' : '' }}</b></div>
          </div>
          <button class="btn btn-primary block" type="button" :disabled="submitting" @click="submit">
            {{ submitting ? '提交中…' : '提交任务审核' }}
          </button>
          <p class="tip">提交后任务进入平台审核，通过后才会在任务大厅展示。</p>
        </section>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.publish { width: 100%; }
.page-head { display: flex; align-items: flex-end; justify-content: space-between; margin-bottom: 18px; }
.page-head h1 { font-size: 22px; margin: 0 0 4px; }
.page-head p { margin: 0; font-size: 12px; color: var(--ink-3); }
.layout { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 16px; align-items: start; }
.card { background: #fff; border: 1px solid var(--line); border-radius: var(--r); box-shadow: var(--sh); }
.pad { padding: 18px; margin-bottom: 14px; }
.panel-title { font-size: 14px; font-weight: 800; margin: 0 0 14px; }
.links-title { margin-top: 22px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.field { display: flex; flex-direction: column; gap: 6px; font-size: 12px; font-weight: 600; }
.field.full { grid-column: 1 / -1; }
.field input, .field select, .field textarea { border: 1px solid var(--line); border-radius: 9px; padding: 10px 11px; font-size: 12px; font-family: inherit; outline: none; background: #fff; }
.field input:focus, .field select:focus, .field textarea:focus { border-color: var(--brand); }
.dropzone { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 7px; min-height: 92px; border: 1px dashed var(--line); border-radius: 10px; background: #FAFAFC; color: var(--ink-2); font-size: 12px; cursor: pointer; }
.dropzone.ref { min-height: 76px; background: #F8F7FF; border-color: #D9D3FF; }
.dropzone input { display: none; }
.dropzone .icon { width: 22px; height: 22px; }
.thumbs { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
.thumb-item { position: relative; width: 72px; height: 72px; border-radius: 8px; overflow: hidden; border: 1px solid var(--line); }
.thumb-item img { width: 100%; height: 100%; object-fit: cover; }
.thumb-item button { position: absolute; top: 2px; right: 2px; width: 18px; height: 18px; border: none; border-radius: 50%; background: rgba(0,0,0,.6); color: #fff; font-size: 12px; cursor: pointer; line-height: 1; }
.tip { font-size: 11px; color: var(--ink-3); line-height: 1.7; margin: 0 0 10px; }
.link-form { display: grid; grid-template-columns: 1fr 1.5fr auto; gap: 8px; }
.link-form input { border: 1px solid var(--line); border-radius: 8px; padding: 9px 10px; font-size: 12px; outline: none; }
.link-list { margin-top: 10px; }
.link-item { display: flex; align-items: center; gap: 8px; padding: 8px 0; border-bottom: 1px solid var(--line); }
.link-item a { flex: 1; font-size: 11px; color: var(--brand); text-decoration: none; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.link-item button { border: none; background: #FEF0F0; color: #DC2626; border-radius: 6px; padding: 5px 9px; font-size: 10px; cursor: pointer; }
.sticky { position: sticky; top: 16px; }
.switch-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 16px 0; }
.switch-row b { font-size: 12px; display: block; }
.switch-row small { font-size: 10px; color: var(--ink-3); }
.switch-row input { width: 18px; height: 18px; accent-color: var(--brand); }
.summary { border-top: 1px solid var(--line); padding-top: 12px; }
.summary div { display: flex; justify-content: space-between; font-size: 11px; padding: 5px 0; color: var(--ink-3); }
.summary b { color: var(--ink-2); }
.btn { border: none; border-radius: 9px; padding: 9px 15px; font-size: 12px; font-weight: 700; cursor: pointer; font-family: inherit; }
.btn-primary { background: var(--brand); color: #fff; }
.btn-outline { background: #fff; border: 1px solid var(--line); color: var(--ink-2); }
.btn.block { width: 100%; margin-top: 16px; }
.btn:disabled { opacity: .6; cursor: not-allowed; }
</style>
