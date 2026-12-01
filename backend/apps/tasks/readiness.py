"""达人资料完整度的任务域桥接层。

判定口径（身高/体重/三围/用户类型、年龄或年龄保密、日常照 ≥ 6 张、收货地址）
统一收敛在 accounts 域，由 ``apps.accounts.services.check_talent_readiness`` 实现；
任务域只负责调用，避免两处规则漂移。

accounts 域与本模块并行开发，因此这里用延迟导入 + 容错：
- 函数缺失（ImportError）时走保守分支「资料不完整」，由调用方返回 PROFILE_INCOMPLETE；
- 执行异常只兜「签名变更 / 反向 OneToOne 意外」等非预期路径（accounts 的实现本身不抛异常，
  最坏情况是返回三项全缺失），同样降级为资料不完整，绝不冒泡成 500。
"""
from __future__ import annotations

import logging

from .constants import READINESS_MISSING_PARTS

logger = logging.getLogger(__name__)


def _resolve_checker():
    """取 accounts 侧的 readiness 实现；两种命名都兼容，缺失返回 None。"""
    try:
        from apps.accounts.services import check_talent_readiness as _check
        return _check
    except ImportError:
        pass
    try:
        from apps.accounts.services import build_readiness as _check
        return _check
    except ImportError:
        return None


def check_talent_readiness(user):
    """返回 ``(ready, missing)``。

    :param user: 待校验的达人用户
    :return: ready 为 True 表示资料齐全可报名；missing 为缺失项列表，
             取值 profile / photos / address。
    """
    checker = _resolve_checker()
    if checker is None:
        # accounts 侧能力尚未就绪：保守判定为资料不完整，但不影响接口可用性。
        logger.debug('accounts readiness 能力未就绪，报名按资料不全处理')
        return False, list(READINESS_MISSING_PARTS)

    try:
        result = checker(user) or {}
    except Exception:  # noqa: BLE001 - 资料判定失败不能拖垮报名主流程
        logger.warning('达人资料完整度校验异常 user=%s', getattr(user, 'pk', None), exc_info=True)
        return False, list(READINESS_MISSING_PARTS)

    missing = [str(item) for item in (result.get('missing') or []) if item]
    ready = bool(result.get('ready')) and not missing
    return ready, missing
