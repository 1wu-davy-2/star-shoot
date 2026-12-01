"""社区业务服务：内容审核、发帖、点赞、自动发帖开关。"""

import json
import logging
import re

from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import F, Value
from django.db.models.functions import Greatest

from common.exceptions import BizError

from .constants import CONTENT_STATUS, POST_CATEGORY, VISIBILITY
from .models import CommunityLike, CommunityPost

logger = logging.getLogger(__name__)

# 简单敏感词库（平台风控兜底，命中后进入人工复审，不对外展示）
SENSITIVE_WORDS = (
    "赌博",
    "诈骗",
    "刷单",
    "违禁",
    "虚假宣传",
    "敏感词",
    "代开发票",
    "走私",
)

_AUTO_POST_CACHE_KEY = "community:auto_post_enabled:{user_id}"


def check_content(text):
    """关键词过滤。

    Returns:
        (bool, str): 通过返回 (True, "")；命中返回 (False, 命中原因)。
    """
    if not text:
        return True, ""
    for word in SENSITIVE_WORDS:
        if word in text:
            return False, f"内容包含敏感词：{word}"
    return True, ""


def normalize_images(value):
    """把 JSON 列表 / 逗号分隔字符串统一成字符串列表。"""
    if not value:
        return []
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value if item]
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return []
        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return [str(item) for item in parsed if item]
            except (ValueError, TypeError):
                pass
        return [part.strip() for part in re.split(r"[,;，；]", raw) if part.strip()]
    return []


def create_post(user, data):
    """手动发帖。data 可包含 title/content/images/category/visibility/order_id。"""
    title = (data.get("title") or "").strip()
    content = (data.get("content") or "").strip()
    passed, reason = check_content(f"{title} {content}")
    if not passed:
        raise BizError(reason)

    post = CommunityPost(
        user=user,
        title=title,
        content=content,
        images=normalize_images(data.get("images")),
        category=data.get("category") or POST_CATEGORY.RECOMMEND,
        visibility=data.get("visibility") or VISIBILITY.PUBLIC,
        is_auto=bool(data.get("is_auto", False)),
        content_status=data.get("content_status") or CONTENT_STATUS.APPROVED,
    )
    # 带 order_id 的手动帖同样关联订单以标记来源（is_auto 仍为 False）
    if data.get("order_id") is not None:
        post.order_id = data["order_id"]
    post.save()
    return post


def toggle_like(post, user):
    """点赞 / 取消点赞，返回 (当前是否已点赞, 最新点赞数)，并发安全。"""
    with transaction.atomic():
        locked = CommunityPost.objects.select_for_update().get(pk=post.pk)
        like = CommunityLike.objects.filter(post=locked, user=user).first()
        if like:
            like.delete()
            CommunityPost.objects.filter(pk=locked.pk).update(
                like_count=Greatest(F("like_count") - Value(1), Value(0))
            )
            liked = False
        else:
            try:
                CommunityLike.objects.create(post=locked, user=user)
            except IntegrityError:
                # 并发下已被其它请求创建，视为已点赞
                return True, CommunityPost.objects.get(pk=locked.pk).like_count
            CommunityPost.objects.filter(pk=locked.pk).update(
                like_count=F("like_count") + Value(1)
            )
            liked = True
        locked.refresh_from_db(fields=["like_count"])
        return liked, locked.like_count


def set_auto_post_enabled(user, enabled):
    """设置用户的「完成后自动发帖」开关。

    优先使用 Redis（Django cache）键，不强依赖 accounts 的字段；
    若 UserProfile 恰好有 auto_post_enabled 字段则一并同步。
    """
    enabled = bool(enabled)
    cache.set(_AUTO_POST_CACHE_KEY.format(user_id=user.pk), enabled)
    profile = getattr(user, "profile", None)
    if profile is not None and hasattr(profile, "auto_post_enabled"):
        try:
            profile.auto_post_enabled = enabled
            profile.save(update_fields=["auto_post_enabled"])
        except Exception as exc:  # pragma: no cover - accounts 模型差异兜底
            logger.warning("[community] 同步用户自动发帖开关失败: %s", exc)
    return enabled


def is_auto_post_enabled(user):
    """读取自动发帖开关，默认开启（即完成后默认公开自动发帖）。"""
    if user is None or not getattr(user, "pk", None):
        return True
    cached = cache.get(_AUTO_POST_CACHE_KEY.format(user_id=user.pk))
    if cached is not None:
        return bool(cached)
    profile = getattr(user, "profile", None)
    if profile is not None and hasattr(profile, "auto_post_enabled"):
        return bool(profile.auto_post_enabled)
    return True
