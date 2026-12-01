from django.db import models


class POST_CATEGORY(models.TextChoices):
    """帖子频道 / 品类圈子。"""

    RECOMMEND = "recommend", "推荐"
    FASHION = "fashion", "服饰圈"
    BEAUTY = "beauty", "美妆圈"
    ACCESSORY = "accessory", "饰品圈"
    EXPERIENCE = "experience", "经验分享"


class VISIBILITY(models.TextChoices):
    """可见范围：默认公开。"""

    PUBLIC = "public", "公开"
    PRIVATE = "private", "私密"


class CONTENT_STATUS(models.TextChoices):
    """内容审核状态。pending 表示待人工复审，不对外展示。"""

    PENDING = "pending", "待审核"
    APPROVED = "approved", "已通过"
    REJECTED = "rejected", "已拒绝"


# 便于直接引用的元组形式（兼容以 choices=POST_CATEGORY 方式使用）
POST_CATEGORY_CHOICES = POST_CATEGORY.choices
VISIBILITY_CHOICES = VISIBILITY.choices
CONTENT_STATUS_CHOICES = CONTENT_STATUS.choices
