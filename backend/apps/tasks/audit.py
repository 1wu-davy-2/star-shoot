"""审计日志的任务域桥接层。

ops 域提供 ``apps.ops.models.AuditLog.record(...)``；ops 与本模块并行开发，
因此这里用延迟导入 + try/except 容错：审计失败只记 warning，
绝不影响发布任务、审核报名、发货等主流程。
"""
from __future__ import annotations

import logging

from django.db import connection, transaction

logger = logging.getLogger(__name__)


def schedule_audit(func, **kwargs):
    """在「事务提交后」写审计，业务失败不留假记录。

    - 处于 ``transaction.atomic`` 内：等最外层事务真正提交后执行，回滚则回调丢弃；
    - 不在事务中（含当前未启用 ATOMIC_REQUESTS 的情形）：立即执行，等价直接调用；
    - ``robust=True``（Django 4.2+）：回调异常只记日志，不影响业务响应。

    这里显式判断 ``connection.in_atomic_block``（纯内存属性，不触发 ensure_connection），
    而不是无条件调 ``transaction.on_commit``：后者在「非事务路径」上会先
    ``get_autocommit()`` → ``ensure_connection()``，DB 不可达时在注册阶段就抛
    OperationalError（``robust`` 保护不到那一步）。

    用 on_commit 而不是「块外直接调用」，可避免将来开启 ATOMIC_REQUESTS 后
    审计落进请求事务、随业务一起回滚或污染事务。

    两点约定（改本模块时请守住）：
    1. ``robust=True`` 会吞掉回调异常，失败是静默的 —— 回归只能靠「migrate 后
       发一次审核 → 查 AuditLog 是否 +1」这类端到端对账发现，单测覆盖不到静默丢记录；
    2. 回调可能在请求结束后才执行，函数内只能读已加载的模型字段与 request.headers，
       不要读会触发懒加载的属性（如 request.user 的关联对象）。
    """
    if connection.in_atomic_block:
        transaction.on_commit(lambda: func(**kwargs), robust=True)
    else:
        func(**kwargs)


def record_audit(
    *,
    action,
    target_type,
    target_id='',
    summary='',
    actor=None,
    changes=None,
    request=None,
):
    """写一条审计日志，返回是否写入成功。

    :param action: 动作标识，如 create / review / ship
    :param target_type: 目标类型，如 task / application / order
    :param target_id: 目标主键（内部统一转字符串）
    :param summary: 人类可读摘要
    :param actor: 操作人 User，可为空
    :param changes: 变更明细 dict
    :param request: 触发请求，用于记录 IP / UA
    """
    try:
        from apps.ops.models import AuditLog
    except Exception:  # noqa: BLE001 - ops 未就绪（模块缺失或 app 未安装）
        # 用 warning 而非 debug：审计静默丢失是合规风险，必须能在 INFO 级别日志里看到
        logger.warning('AuditLog 未就绪，审计被跳过 action=%s target=%s', action, target_type)
        return False

    try:
        created = AuditLog.record(
            actor=actor,
            action=action,
            target_type=target_type,
            target_id=str(target_id or ''),
            summary=summary,
            changes=changes or {},
            request=request,
        )
    except Exception:  # noqa: BLE001 - 审计异常不得阻断业务
        logger.warning(
            '审计日志写入失败 action=%s target=%s#%s', action, target_type, target_id,
            exc_info=True,
        )
        return False

    if created is None:
        # ops 侧已记录详细堆栈，这里再留一条 warning 保证「审计没落库」不会被静默吞掉
        # （默认 LOG_LEVEL=INFO，debug 级等于关闭）。
        logger.warning(
            '审计日志未落库（ops 侧已记录原因） action=%s target=%s#%s',
            action, target_type, target_id,
        )
        return False
    return True


# ---------------------------------------------------------------------------
# 业务动作的语义化包装：调用点只关心「谁对什么做了什么」
# ---------------------------------------------------------------------------
def log_task_published(task, actor=None, request=None):
    """商家发布任务（进入待审核）。"""
    return record_audit(
        actor=actor,
        action='create',
        target_type='task',
        target_id=task.pk,
        summary='发布任务 #%s「%s」' % (task.pk, task.title),
        changes={
            'title': task.title,
            'category': task.category,
            'type': task.type,
            'status': task.status,
            'quantity': task.quantity,
        },
        request=request,
    )


def log_task_reviewed(task, approved=True, actor=None, request=None, note=''):
    """平台审核任务：通过 → recruiting，驳回 → 保持待审核/关闭。

    平台审核入口在 ops 域，此函数供 ops 复用，保证任务审核的审计口径一致。
    """
    return record_audit(
        actor=actor,
        action='approve' if approved else 'reject',
        target_type='task',
        target_id=task.pk,
        summary='%s任务 #%s「%s」' % ('审核通过' if approved else '驳回', task.pk, task.title),
        changes={
            'approved': bool(approved),
            'status': task.status,
            'review_note': note or task.review_note,
        },
        request=request,
    )


def log_application_reviewed(application, accepted=True, actor=None, request=None):
    """商家审核报名：通过 → 派单，拒绝 → rejected。"""
    return record_audit(
        actor=actor,
        action='approve' if accepted else 'reject',
        target_type='application',
        target_id=application.pk,
        summary='%s报名 #%s（任务 #%s）' % (
            '审核通过' if accepted else '拒绝', application.pk, application.task_id,
        ),
        changes={
            'accepted': bool(accepted),
            'status': application.status,
            'task_id': application.task_id,
            'talent_id': application.user_id,
        },
        request=request,
    )


def log_order_shipped(order, actor=None, request=None):
    """商家发货：记录发货单号与快递公司。

    ops 的 AuditAction 没有独立 ship 取值，发货按「修改」归档（create/update/review 三选一的最近语义）。
    """
    return record_audit(
        actor=actor,
        action='update',
        target_type='order',
        target_id=order.pk,
        summary='订单 #%s 发货，%s %s' % (order.pk, order.ship_company, order.ship_no),
        changes={
            'ship_no': order.ship_no,
            'ship_company': order.ship_company,
            'status': order.status,
            'task_id': order.task_id,
        },
        request=request,
    )
