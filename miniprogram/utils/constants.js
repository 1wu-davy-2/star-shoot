/** 类目（与后端 14 项一致） */
const CATEGORIES = [
  { value: '', label: '全部' },
  { value: 'fashion', label: '服饰' },
  { value: 'beauty', label: '美妆' },
  { value: 'accessory', label: '饰品' },
  { value: 'bag', label: '箱包' },
  { value: 'digital', label: '数码' },
  { value: 'shoes', label: '鞋靴' },
  { value: 'food', label: '食品' },
  { value: 'home', label: '家居' },
  { value: 'baby', label: '母婴' },
  { value: 'sports', label: '运动' },
  { value: 'pet', label: '宠物' },
  { value: 'book', label: '图书' },
  { value: 'appliance', label: '家电' },
  { value: 'other', label: '其他' },
]

const CATEGORY_LABELS = {
  fashion: '服饰', beauty: '美妆', accessory: '饰品', bag: '箱包',
  digital: '数码', shoes: '鞋靴', food: '食品', home: '家居',
  baby: '母婴', sports: '运动', pet: '宠物', book: '图书',
  appliance: '家电', other: '其他',
}

const TASK_TYPE_LABELS = { ship: '寄拍', gift: '赠拍' }

const ORDER_STATUS_LABELS = {
  applied: '已报名', selected: '已派单', shipped: '已发货',
  shooting: '待拍摄', submitted: '待审核', returning: '待寄回',
  completed: '已完成',
}

const NOTICE_LEVEL_LABELS = { info: '普通', warning: '提醒', important: '重要' }

module.exports = {
  CATEGORIES,
  CATEGORY_LABELS,
  TASK_TYPE_LABELS,
  ORDER_STATUS_LABELS,
  NOTICE_LEVEL_LABELS,
}
