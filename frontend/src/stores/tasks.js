import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { tasksApi } from '@/api/modules/tasks'
import { TASK_CATEGORY_LABELS, labelOf } from '@/constants/enums'

/** 任务大厅 / 我的任务状态与筛选 */
export const useTasksStore = defineStore('tasks', () => {
  const tasks = ref([])
  const orders = ref([])
  const category = ref('全部')
  const sort = ref('推荐')
  const statusFilter = ref('全部')
  const loading = ref(false)

  const filteredTasks = computed(() => {
    let list = tasks.value
    if (category.value !== '全部') {
      // 后端返回英文类目码（fashion/beauty/...），筛选栏用中文，统一归一化后比较
      list = list.filter((t) => labelOf(TASK_CATEGORY_LABELS, t.category) === category.value)
    }
    if (sort.value === '佣金最高') {
      list = [...list].sort((a, b) => (b.commission || 0) - (a.commission || 0))
    } else if (sort.value === '最新发布') {
      list = [...list].sort((a, b) => new Date(b.created_at || 0) - new Date(a.created_at || 0))
    } else if (sort.value === '低门槛') {
      list = [...list].filter((t) => (t.min_level || 1) <= 2)
    } else if (sort.value === '赠拍') {
      list = list.filter((t) => t.type === 'gift' || t.type === '赠拍' || t.sample_keep)
    }
    return list
  })

  const filteredOrders = computed(() => {
    if (statusFilter.value === '全部') return orders.value
    return orders.value.filter((o) => o.status === statusFilter.value)
  })

  async function fetchTasks(params = {}) {
    loading.value = true
    try {
      const data = await tasksApi.getTasks(params)
      tasks.value = Array.isArray(data) ? data : (data?.items || data?.list || [])
      return tasks.value
    } catch (e) {
      // 后端未就绪时保留现有（mock）数据，不阻断页面展示
      return tasks.value
    } finally {
      loading.value = false
    }
  }

  async function fetchOrders(params = {}) {
    loading.value = true
    try {
      const data = await tasksApi.getOrders(params)
      orders.value = Array.isArray(data) ? data : (data?.items || data?.list || [])
      return orders.value
    } catch (e) {
      return orders.value
    } finally {
      loading.value = false
    }
  }

  async function applyTask(id, payload = {}) {
    return tasksApi.applyTask(id, payload)
  }

  function setCategory(value) { category.value = value }
  function setSort(value) { sort.value = value }
  function setStatusFilter(value) { statusFilter.value = value }

  return {
    tasks, orders, category, sort, statusFilter, loading,
    filteredTasks, filteredOrders,
    fetchTasks, fetchOrders, applyTask,
    setCategory, setSort, setStatusFilter,
  }
})
