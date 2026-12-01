"""用户域信号接收器：订单完成后累加完成单数并重算接单等级。

与 community（自动发帖）、wallet（佣金结算）监听同一个
``apps.tasks.signals.order_completed``，三者互不依赖。
"""

import logging

from django.db import transaction

logger = logging.getLogger(__name__)


def on_order_completed(sender=None, order=None, **kwargs):
    """订单完成：给达人累计完成单数 +1，并按阈值重算 1-9 级。

    幂等：以订单主键去重（同一订单重复发送信号不会重复累加）。
    """
    talent_id = getattr(order, "talent_id", None)
    order_id = getattr(order, "pk", None)
    if not talent_id or not order_id:
        return

    try:
        from .models import OrderCompletionLog
        from .services import recalc_user_level

        with transaction.atomic():
            # 幂等键：同一订单只记一次
            _, created = OrderCompletionLog.objects.get_or_create(
                order_id=order_id, defaults={"user_id": talent_id}
            )
            if not created:
                return

            from django.contrib.auth import get_user_model

            User = get_user_model()
            user = User.objects.select_for_update().get(pk=talent_id)
            user.completed_orders = (user.completed_orders or 0) + 1
            user.save(update_fields=["completed_orders", "updated_at"])
            recalc_user_level(user)
    except Exception as exc:  # pragma: no cover - 不影响订单主流程
        logger.warning(
            "[accounts] 更新完成单数/等级失败 order_id=%s talent_id=%s: %s",
            order_id,
            talent_id,
            exc,
        )


DISPATCH_UID = "accounts.level_on_order_completed"


def _connect():
    """连接 tasks 的订单完成信号（tasks 未就绪时容错，不影响启动）。"""
    try:
        from apps.tasks.signals import order_completed
    except Exception as exc:  # pragma: no cover
        logger.info("[accounts] order_completed 信号暂不可用: %s", exc)
        return
    try:
        order_completed.connect(
            on_order_completed, dispatch_uid=DISPATCH_UID, weak=False
        )
    except Exception as exc:  # pragma: no cover
        logger.warning("[accounts] 注册订单完成接收器失败: %s", exc)


_connect()
