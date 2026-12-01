"""订单完成事件的佣金结算接收器。

设计要点：
1. 监听 tasks.signals.order_completed，与 community 的接收器并存；
2. 接收器内部吞掉所有异常，避免中断同一信号上的其他接收器；
3. 模块导入期做容错，tasks app 尚未就绪时不影响 Django 启动；
4. 不记录订单以外的敏感信息。
"""

import logging

from django.dispatch import receiver

try:
    from apps.tasks.signals import order_completed
except Exception:  # tasks app 缺失或尚未就绪时跳过注册
    order_completed = None

logger = logging.getLogger(__name__)


if order_completed is not None:

    @receiver(order_completed, dispatch_uid="wallet.settle_on_order_completed")
    def on_order_completed(sender, order=None, **kwargs):
        """订单完成后结算达人佣金，失败仅记录错误，不影响其他接收器。"""
        if order is None:
            order = kwargs.get("instance")
        if order is None:
            return
        try:
            from .services import settle_order_commission

            settle_order_commission(order)
        except Exception:
            # 不向外抛出，保证 community 等其他接收器仍可执行
            logger.exception("wallet: 订单佣金结算失败，订单ID=%s", getattr(order, "id", None))
