/**
 * 后端枚举值 → 中文展示文案
 * 与 backend/apps/{accounts,tasks,community,wallet}/constants.py、docs/API.md 保持一致。
 * 前端请求一律使用英文枚举值；页面展示统一走这里的 label 映射。
 */

export const ROLE = {
  TALENT: 'talent',
  MERCHANT: 'merchant',
  ADMIN: 'admin',
}

export const TASK_TYPE_LABELS = {
  ship: '寄拍',
  gift: '赠拍',
}

// 任务类目：与后端 TASK_CATEGORY 枚举（14 项）保持一致，
// 后端仍以自由字符串存储，前端展示统一走此映射。
export const TASK_CATEGORY_LABELS = {
  fashion: '服饰',
  beauty: '美妆',
  accessory: '饰品',
  bag: '箱包',
  digital: '数码',
  shoes: '鞋靴',
  food: '食品',
  home: '家居',
  baby: '母婴',
  sports: '运动',
  pet: '宠物',
  book: '图书',
  appliance: '家电',
  other: '其他',
}

export const TASK_STATUS_LABELS = {
  pending_review: '待审核',
  recruiting: '招募中',
  closed: '已结束',
}

export const ORDER_STATUS_LABELS = {
  applied: '已报名',
  selected: '已派单',
  shipped: '已发货',
  shooting: '待拍摄',
  submitted: '待审核',
  returning: '待寄回',
  completed: '已完成',
}

export const POST_CATEGORY_LABELS = {
  recommend: '推荐',
  fashion: '服饰圈',
  beauty: '美妆圈',
  accessory: '饰品圈',
  experience: '经验分享',
}

export const WITHDRAW_STATUS_LABELS = {
  pending: '待审核',
  approved: '已通过',
  rejected: '已驳回',
  paid: '已打款',
}

/** 平台公告级别（ops 域）；tag 样式与语义色对应 */
export const NOTICE_LEVEL_LABELS = {
  info: '普通',
  warning: '提醒',
  important: '重要',
}

export const NOTICE_LEVEL_TONES = {
  info: 'b',
  warning: 'y',
  important: 'r',
}

export const TXN_TYPE_LABELS = {
  commission_in: '佣金收入',
  withdraw: '提现',
  platform_fee: '服务费',
  refund: '退款',
}

/** 取枚举对应的中文；未命中时原样返回（兼容后端自由字符串类目） */
export function labelOf(map, value, fallback = '—') {
  if (value === undefined || value === null || value === '') return fallback
  return map[value] || value
}
