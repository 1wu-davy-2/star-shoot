"""Celery 异步任务：订单完成后自动生成社区帖子。"""

import logging

from celery import shared_task
from django.apps import apps
from django.conf import settings
from django.db import transaction

from .constants import CONTENT_STATUS, POST_CATEGORY, VISIBILITY
from .models import CommunityPost
from .services import check_content, is_auto_post_enabled, normalize_images

logger = logging.getLogger(__name__)

DEFAULT_REVIEW = "整体体验很棒，商品质量不错，拍摄效果也很满意，好评推荐给大家！"
DEFAULT_PRODUCT = "寄拍商品"
# tasks app 的状态流转备注属于流程文案，不能当成用户评价
GENERIC_NOTES = {
    "达人提交成片",
    "达人已寄回商品",
    "商家确认收货，订单完成",
    "订单完成",
    "报名通过，生成订单",
}
# tasks.Task.category 是自由文本类目，映射到社区频道
CATEGORY_ALIASES = {
    "服饰": POST_CATEGORY.FASHION,
    "服装": POST_CATEGORY.FASHION,
    "服饰圈": POST_CATEGORY.FASHION,
    "美妆": POST_CATEGORY.BEAUTY,
    "美妆圈": POST_CATEGORY.BEAUTY,
    "饰品": POST_CATEGORY.ACCESSORY,
    "配饰": POST_CATEGORY.ACCESSORY,
    "饰品圈": POST_CATEGORY.ACCESSORY,
    "经验": POST_CATEGORY.EXPERIENCE,
    "经验分享": POST_CATEGORY.EXPERIENCE,
}


def _first_value(obj, names, default=""):
    """从对象上按顺序取第一个非空属性，兼容 tasks app 的字段命名差异。"""
    if obj is None:
        return default
    for name in names:
        try:
            value = getattr(obj, name, None)
        except Exception:  # 关联对象不存在等
            continue
        if value:
            return str(value)
    return default


def _resolve_category(order):
    task = getattr(order, "task", None)
    for source in (order, task):
        value = _first_value(source, ("category", "circle", "channel"))
        if value in POST_CATEGORY.values:
            return value
        if value in CATEGORY_ALIASES:
            return CATEGORY_ALIASES[value]
    return POST_CATEGORY.RECOMMEND


def _resolve_user(order):
    for name in ("user", "talent", "creator", "member"):
        try:
            user = getattr(order, name, None)
        except Exception:
            user = None
        if user is not None:
            return user
    user_id = getattr(order, "user_id", None)
    if user_id:
        try:
            user_model = apps.get_model(settings.AUTH_USER_MODEL)
            return user_model.objects.filter(pk=user_id).first()
        except Exception:
            return None
    return None


@shared_task(bind=True, name="community.tasks.auto_post_on_order_complete")
def auto_post_on_order_complete(self, order_id):
    """订单完成 -> 生成公开自动帖。

    幂等键为 order_id：只要该订单已有社区帖（自动或手动带 order_id），直接跳过。
    用户关闭自动发帖开关时不生成。命中敏感词则置为 pending，进入人工复审且不公开。
    """
    try:
        order_model = apps.get_model("tasks", "Order")
    except Exception as exc:
        logger.info("[community] tasks.Order 不可用，跳过自动发帖: %s", exc)
        return None

    order = order_model.objects.filter(pk=order_id).first()
    if order is None:
        logger.info("[community] 订单不存在，跳过自动发帖 order_id=%s", order_id)
        return None

    user = _resolve_user(order)
    if user is None:
        logger.warning("[community] 订单无所属用户，跳过自动发帖 order_id=%s", order_id)
        return None

    if not is_auto_post_enabled(user):
        logger.info("[community] 用户已关闭自动发帖 order_id=%s", order_id)
        return None

    images = normalize_images(getattr(order, "submitted_images", None))
    review = _first_value(
        order,
        ("review", "review_content", "comment", "review_text", "evaluation", "feedback", "appraise"),
    )
    # tasks.Order 当前没有独立评价字段：提交成片时的订单备注可作为用户评价来源
    if not review:
        note = _first_value(order, ("note",))
        if note and note not in GENERIC_NOTES:
            review = note
    if not review:
        review = DEFAULT_REVIEW
    product = _first_value(
        order,
        ("product_name", "goods_name", "item_name", "product_title", "goods_title"),
    )
    if not product:
        product = _first_value(
            getattr(order, "task", None),
            ("goods_name", "product_name", "title", "name"),
            DEFAULT_PRODUCT,
        )

    title = f"{product} 寄拍体验分享"
    content = (
        f"在星拍完成了一次「{product}」的寄拍，{review} "
        "成片为本人真实拍摄，体验很好，推荐给大家！"
    )

    passed, reason = check_content(content)
    status = CONTENT_STATUS.APPROVED if passed else CONTENT_STATUS.PENDING
    if not passed:
        logger.info("[community] 自动帖命中风控，转入人工复审 order_id=%s: %s", order_id, reason)

    with transaction.atomic():
        # 事务内二次校验，避免并发重复生成
        if CommunityPost.objects.filter(order_id=order_id).exists():
            logger.info("[community] 订单已生成社区帖，跳过 order_id=%s", order_id)
            return None
        post = CommunityPost.objects.create(
            user=user,
            order_id=order_id,
            title=title,
            content=content,
            images=images,
            category=_resolve_category(order),
            visibility=VISIBILITY.PUBLIC,
            is_auto=True,
            content_status=status,
        )

    logger.info("[community] 自动发帖成功 post_id=%s order_id=%s", post.pk, order_id)
    return post.pk
