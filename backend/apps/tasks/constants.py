"""任务域常量定义。

所有对外暴露的状态值均为小写英文字符串，DRF 序列化与前端直接使用这些值。
"""
from django.db import models


class TASK_TYPE(models.TextChoices):
    """任务类型：寄拍 / 赠拍。"""
    SHIP = 'ship', '寄拍'
    GIFT = 'gift', '赠拍'


class TASK_CATEGORY(models.TextChoices):
    """商品类目：发布任务时下拉选择，前端通过 GET /api/v1/tasks/categories 获取。

    Task.category 仍按自由字符串存储（不加数据库枚举约束），
    以免打断历史数据与运营后台的临时类目；本枚举只作为对外字典与前端渲染来源。
    """
    FASHION = 'fashion', '服饰'
    BEAUTY = 'beauty', '美妆'
    ACCESSORY = 'accessory', '饰品'
    BAG = 'bag', '箱包'
    DIGITAL = 'digital', '数码'
    SHOES = 'shoes', '鞋靴'
    FOOD = 'food', '食品'
    HOME = 'home', '家居'
    BABY = 'baby', '母婴'
    SPORTS = 'sports', '运动'
    PET = 'pet', '宠物'
    BOOK = 'book', '图书'
    APPLIANCE = 'appliance', '家电'
    OTHER = 'other', '其他'


class TASK_STATUS(models.TextChoices):
    """任务生命周期。"""
    DRAFT = 'draft', '草稿'
    PENDING_REVIEW = 'pending_review', '待审核'
    RECRUITING = 'recruiting', '招募中'
    CLOSED = 'closed', '已关闭'


class APPLY_STATUS(models.TextChoices):
    """报名审核状态。"""
    PENDING = 'pending', '待审核'
    ACCEPTED = 'accepted', '已通过'
    REJECTED = 'rejected', '已拒绝'


class ORDER_STATUS(models.TextChoices):
    """订单五步状态机（含起点共 7 个节点）。

    applied(已报名) → selected(已派单) → shipped(商家已发货)
        → shooting(拍摄中) → submitted(待审核/已提交成片)
        → returning(待寄回) → completed(已完成)
    """
    APPLIED = 'applied', '已报名'
    SELECTED = 'selected', '已派单'
    SHIPPED = 'shipped', '商家已发货'
    SHOOTING = 'shooting', '拍摄中'
    SUBMITTED = 'submitted', '待审核'
    RETURNING = 'returning', '待寄回'
    COMPLETED = 'completed', '已完成'


# 合法的状态流转表。任何未列出的流转都视为非法。
ORDER_TRANSITIONS = {
    ORDER_STATUS.APPLIED: (ORDER_STATUS.SELECTED,),
    ORDER_STATUS.SELECTED: (ORDER_STATUS.SHIPPED,),
    ORDER_STATUS.SHIPPED: (ORDER_STATUS.SHOOTING,),
    ORDER_STATUS.SHOOTING: (ORDER_STATUS.SUBMITTED,),
    ORDER_STATUS.SUBMITTED: (ORDER_STATUS.RETURNING,),
    ORDER_STATUS.RETURNING: (ORDER_STATUS.COMPLETED,),
    ORDER_STATUS.COMPLETED: (),
}

# 达人等级对应的每日报名上限；Lv4+ 不限（None）。
LEVEL_DAILY_APPLY_LIMIT = {
    1: 3,
    2: 5,
    3: 8,
}

# 任务可报名状态
APPLYABLE_TASK_STATUSES = (TASK_STATUS.RECRUITING,)

# 订单状态中文展示（兼容前端直接取用）
ORDER_STATUS_LABELS = {value: label for value, label in ORDER_STATUS.choices}
TASK_STATUS_LABELS = {value: label for value, label in TASK_STATUS.choices}
APPLY_STATUS_LABELS = {value: label for value, label in APPLY_STATUS.choices}
TASK_TYPE_LABELS = {value: label for value, label in TASK_TYPE.choices}
TASK_CATEGORY_LABELS = {value: label for value, label in TASK_CATEGORY.choices}

# 达人报名前置资料缺失项的业务码（与 accounts.check_talent_readiness 的 missing 对齐）
READINESS_MISSING_PROFILE = 'profile'
READINESS_MISSING_PHOTOS = 'photos'
READINESS_MISSING_ADDRESS = 'address'
READINESS_MISSING_PARTS = (
    READINESS_MISSING_PROFILE,
    READINESS_MISSING_PHOTOS,
    READINESS_MISSING_ADDRESS,
)
READINESS_MISSING_LABELS = {
    READINESS_MISSING_PROFILE: '资料不完整',
    READINESS_MISSING_PHOTOS: '日常照不足 6 张',
    READINESS_MISSING_ADDRESS: '缺少收货地址',
}
