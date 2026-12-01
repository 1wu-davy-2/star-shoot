"""运营域枚举常量。

单独成文件，避免 views / serializers / models 循环导入，
也便于前端约定取值。
"""
from django.db import models


class NoticeLevel(models.TextChoices):
    """公告重要程度。"""

    INFO = "info", "普通通知"
    WARNING = "warning", "警告提醒"
    IMPORTANT = "important", "重要公告"


class AuditAction(models.TextChoices):
    """审计动作类型。"""

    CREATE = "create", "新建"
    UPDATE = "update", "修改"
    DELETE = "delete", "删除"
    REVIEW = "review", "审核"
    APPROVE = "approve", "通过"
    REJECT = "reject", "驳回"
    LOGIN = "login", "登录"
    OTHER = "other", "其他"


NOTICE_LEVEL = NoticeLevel
AUDIT_ACTION = AuditAction
