"""运营域服务层：审计写入与变更比对。

其它 app 若需要留痕，直接 ``from apps.ops.services import log_change``，
不要自己去拼 ``AuditLog.objects.create``，以便统一字段与容错策略。
"""
from __future__ import annotations

from typing import Any, Iterable

from .models import AuditLog

# 生成 changes 时关注的公告字段（避免把整份正文塞进日志）
NOTICE_TRACKED_FIELDS: tuple[str, ...] = (
    "title",
    "level",
    "is_pinned",
    "is_active",
    "published_at",
)


def log_change(
    request: Any,
    action: str,
    target_type: str,
    target_id: Any = "",
    summary: str = "",
    changes: Any = None,
) -> "AuditLog | None":
    """给业务 app 复用的审计写入函数。

    :param request: 当前请求；用于取操作人、IP、User-Agent（可为 None）
    :param action: ``create`` / ``update`` / ``delete`` / ``review`` / ``approve``
                   / ``reject`` / ``login`` / ``other``
    :param target_type: 对象类型，如 task / notice / user / order / application
    :param target_id: 对象主键
    :param summary: 人话摘要，如「审核通过报名 #12」
    :param changes: 结构化变更前后值，建议 ``{"before": {...}, "after": {...}}``

    内部委托 ``AuditLog.record``，不会抛异常。
    """
    return AuditLog.record(
        actor=getattr(request, "user", None),
        action=action,
        target_type=target_type,
        target_id=target_id,
        summary=summary,
        changes=changes,
        request=request,
    )


def snapshot(instance: Any, fields: Iterable[str]) -> dict:
    """按字段清单抽取模型快照，用于记录修改前的值。"""
    data: dict[str, Any] = {}
    for name in fields:
        if not hasattr(instance, name):
            continue
        value = getattr(instance, name)
        if hasattr(value, "isoformat"):
            value = value.isoformat()
        data[name] = value
    return data


def build_changes(before: dict, after: dict) -> dict:
    """只保留真正发生变化的字段，产出 ``{"before": {...}, "after": {...}}``。"""
    changed_before: dict[str, Any] = {}
    changed_after: dict[str, Any] = {}
    for key, new_value in after.items():
        old_value = before.get(key)
        if old_value != new_value:
            changed_before[key] = old_value
            changed_after[key] = new_value
    if not changed_before:
        return {}
    return {"before": changed_before, "after": changed_after}
