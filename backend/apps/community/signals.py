"""监听订单完成事件，触发社区自动发帖。

设计要点：
1. tasks app 由并行开发提供，可能尚未安装 / 尚未定义 order_completed 信号，
   本模块在导入时做容错，任何情况下都不会让 Django 启动失败。
2. 接收器只负责「投递异步任务」，真正的写库逻辑在 tasks.py 中，
   并通过 transaction.on_commit 保证订单状态已提交后再读取。
"""

import logging

from django.db import transaction

logger = logging.getLogger(__name__)

DISPATCH_UID = "community.auto_post_on_order_completed"


def _get_order_completed_signal():
    """解析 tasks 的 order_completed 信号，失败则返回 None（容错）。

    使用 apps.tasks 真实包路径直接导入，避免依赖 tasks AppsConfig.ready()
    中注册的 sys.modules 短别名——ready() 执行顺序晚于本模块导入时会解析失败。
    """
    try:
        from apps.tasks.signals import order_completed  # type: ignore
    except Exception as exc:  # 容错：tasks app 未安装或信号未定义
        logger.info(
            "[community] order_completed 信号暂不可用，跳过自动发帖注册: %s", exc
        )
        return None
    return order_completed


def on_order_completed(sender=None, order=None, **kwargs):
    """订单完成后的接收器：投递 Celery 任务，绝不向外抛异常。

    tasks.services.complete_order 是在事务提交后才发送该信号，因此这里无需
    再包 transaction.on_commit——否则回调可能落在请求结束之后、连接已关闭时
    才执行，导致自动发帖静默丢失。broker 不可用（如本地未启 Redis）时降级
    为同步执行，保证业务不丢。
    """
    order_id = getattr(order, "pk", None) or kwargs.get("order_id")
    if order_id is None:
        return
    try:
        # 延迟导入，避免与 tasks.py / services.py 形成循环依赖
        from .tasks import auto_post_on_order_complete

        try:
            auto_post_on_order_complete.delay(order_id)
        except Exception as exc:
            logger.warning(
                "[community] Celery 投递失败，降级同步执行 order_id=%s: %s",
                order_id,
                exc,
            )
            auto_post_on_order_complete(order_id)
    except Exception as exc:  # pragma: no cover - 仅做容错兜底
        logger.warning("[community] 自动发帖失败 order_id=%s: %s", order_id, exc)


_order_completed = _get_order_completed_signal()
if _order_completed is not None:
    try:
        _order_completed.connect(
            on_order_completed,
            dispatch_uid=DISPATCH_UID,
            weak=False,
        )
    except Exception as exc:  # pragma: no cover
        logger.warning("[community] 注册 order_completed 接收器失败: %s", exc)
