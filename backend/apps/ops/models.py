"""运营域数据模型。

- ``Notice``    平台公告，前台只读，后台可增删改（删除为软删）。
- ``AuditLog``  后台关键操作留痕，供合规追溯与后台查询。

设计要点：``AuditLog.record()`` 是给全部业务 app 复用的写入口，
内部做全量容错——**任何异常都不得冒泡影响主业务流程**。
"""
from __future__ import annotations

import json
import logging
from typing import Any

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from common.models import TimeStampedModel

from .constants import AUDIT_ACTION, NOTICE_LEVEL

logger = logging.getLogger(__name__)


def _truncate(value: Any, limit: int) -> str:
    """安全转字符串并按字段长度上限截断，避免超长值导致入库失败。"""
    if value is None:
        return ""
    text = str(value)
    return text[:limit]


def _json_safe(payload: Any) -> dict:
    """把任意结构压成可入库的 JSON（不可序列化对象降级为 str）。"""
    if not payload:
        return {}
    try:
        # round-trip 一次，确保 Decimal / datetime / model 实例等都能落库
        return json.loads(json.dumps(payload, ensure_ascii=False, default=str))
    except Exception:  # pragma: no cover - 兜底，绝不阻断审计写入
        return {"raw": _truncate(payload, 500)}


def actor_display_name(actor: Any) -> str:
    """取操作人可读昵称；优先资料昵称，手机号一律脱敏。"""
    if actor is None or not getattr(actor, "pk", None):
        return ""
    profile = getattr(actor, "profile", None)
    for source in (profile, actor):
        if source is None:
            continue
        nickname = getattr(source, "nickname", None)
        if nickname:
            return _truncate(nickname, 64)
    for field in ("get_full_name", "name", "username", "phone"):
        getter = getattr(actor, field, None)
        value = getter() if callable(getter) else getter
        if value:
            text = str(value)
            if len(text) == 11 and text.isdigit():
                return f"{text[:3]}****{text[-4:]}"
            return _truncate(text, 64)
    return _truncate(f"用户#{actor.pk}", 64)


def _client_ip(request: Any) -> str:
    """取真实客户端 IP，兼容反向代理。"""
    if request is None:
        return ""
    meta = getattr(request, "META", None) or {}
    forwarded = meta.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return _truncate(forwarded.split(",")[0].strip(), 64)
    return _truncate(meta.get("REMOTE_ADDR"), 64)


def _user_agent(request: Any) -> str:
    if request is None:
        return ""
    meta = getattr(request, "META", None) or {}
    return _truncate(meta.get("HTTP_USER_AGENT"), 255)


class Notice(TimeStampedModel):
    """平台公告。置顶公告恒排在列表最前。"""

    title = models.CharField("标题", max_length=200)
    content = models.TextField("正文")
    level = models.CharField(
        "级别",
        max_length=16,
        choices=NOTICE_LEVEL.choices,
        default=NOTICE_LEVEL.INFO,
    )
    is_pinned = models.BooleanField("是否置顶", default=False)
    is_active = models.BooleanField("是否生效", default=True, db_index=True)
    published_at = models.DateTimeField("发布时间", default=timezone.now)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_notices",
        verbose_name="发布人",
    )

    class Meta:
        db_table = "ops_notice"
        ordering = ["-is_pinned", "-published_at"]
        indexes = [
            # 列表主查询：生效中的公告按发布时间倒序，置顶由排序字段处理
            models.Index(fields=["is_active", "-published_at"], name="idx_notice_active_pub"),
        ]
        verbose_name = "平台公告"
        verbose_name_plural = "平台公告"

    def __str__(self) -> str:
        return f"#{self.pk} {self.title}"

    @property
    def level_display(self) -> str:
        return self.get_level_display()


class AuditLog(models.Model):
    """后台修改日志。

    ``actor_name`` 冗余存储操作人昵称：用户被物理删除后仍可追溯是谁改的。
    ``created_at`` 建索引即可覆盖倒序翻页，无需重复建 -created_at 索引。
    """

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name="操作人",
    )
    actor_name = models.CharField("操作人昵称", max_length=64, blank=True)
    action = models.CharField(
        "动作",
        max_length=32,
        choices=AUDIT_ACTION.choices,
        default=AUDIT_ACTION.OTHER,
        db_index=True,
    )
    target_type = models.CharField("对象类型", max_length=32, db_index=True)
    target_id = models.CharField("对象 ID", max_length=64, blank=True)
    summary = models.CharField("摘要", max_length=255, blank=True)
    changes = models.JSONField("字段变更", default=dict, blank=True)
    ip = models.CharField("IP", max_length=64, blank=True)
    user_agent = models.CharField("User-Agent", max_length=255, blank=True)
    created_at = models.DateTimeField("发生时间", auto_now_add=True, db_index=True)

    class Meta:
        db_table = "ops_audit_log"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["target_type", "target_id"], name="idx_alog_target"),
        ]
        verbose_name = "修改日志"
        verbose_name_plural = "修改日志"

    def __str__(self) -> str:
        return f"#{self.pk} {self.actor_name or '-'} {self.action} {self.target_type}:{self.target_id}"

    @property
    def action_display(self) -> str:
        return self.get_action_display()

    @classmethod
    def record(
        cls,
        actor=None,
        action: str = AUDIT_ACTION.OTHER,
        target_type: str = "",
        target_id: Any = "",
        summary: str = "",
        changes: Any = None,
        request=None,
    ) -> "AuditLog | None":
        """统一审计写入入口，供各业务 app 调用。

        用法::

            AuditLog.record(
                actor=request.user,
                action="approve",
                target_type="application",
                target_id=app.pk,
                summary="审核通过报名 #12",
                changes={"before": {"status": "pending"}, "after": {"status": "approved"}},
                request=request,
            )

        :param actor: 操作人；为空时自动取 ``request.user``
        :param action: ``AuditAction`` 取值，非法值降级为 ``other``
        :param target_type: 对象类型，如 task / notice / user / order / application
        :param target_id: 对象主键，任意类型自动转字符串
        :param summary: 人话摘要
        :param changes: 结构化变更前后值（dict 或可序列化对象）
        :param request: 传入后可自动补 IP、User-Agent 与操作人

        容错承诺：本方法**绝不抛异常**，失败仅记日志并返回 ``None``，
        以免审计写入失败影响主业务事务。

        事务安全：写入包在独立 savepoint 中。若调用方正处于自己的
        ``transaction.atomic()`` 内，我的 INSERT 失败只会回滚到本 savepoint，
        不会把调用方的事务标记为 needs_rollback——否则即便我 catch 住异常，
        调用方后续 commit 仍会抛 TransactionManagementError，等于审计把小业务带崩。
        """
        try:
            if actor is None and request is not None:
                candidate = getattr(request, "user", None)
                if getattr(candidate, "is_authenticated", False):
                    actor = candidate
            if not getattr(actor, "pk", None):
                actor = None

            if action not in AUDIT_ACTION.values:
                action = AUDIT_ACTION.OTHER

            with transaction.atomic():
                return cls.objects.create(
                    actor=actor,
                    actor_name=actor_display_name(actor),
                    action=action,
                    target_type=_truncate(target_type, 32),
                    target_id=_truncate(target_id, 64),
                    summary=_truncate(summary, 255),
                    changes=_json_safe(changes),
                    ip=_client_ip(request),
                    user_agent=_user_agent(request),
                )
        except Exception:  # pragma: no cover - 审计失败不得影响业务
            logger.warning("审计日志写入失败", exc_info=True)
            return None
