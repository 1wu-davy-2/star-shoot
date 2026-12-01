"""公共抽象模型。"""
from __future__ import annotations

from django.db import models


class TimeStampedModel(models.Model):
    """带创建/更新时间戳的抽象基类；业务模型直接继承即可。"""

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间", db_index=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        abstract = True
        ordering = ["-created_at"]
