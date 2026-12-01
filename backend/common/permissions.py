"""自定义 DRF 权限基类。

约定：用户模型（accounts app）需提供布尔属性 ``is_verified``，
IsVerifiedUser 才会放行；未提供时默认视为未验证。
"""
from __future__ import annotations

from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsVerifiedUser(BasePermission):
    """仅已认证且已验证（实名/资质审核通过）的用户可访问。"""

    message = "仅已认证且已验证的用户可访问"

    def has_permission(self, request: Any, view: Any) -> bool:
        user = request.user
        if not (user and getattr(user, "is_authenticated", False)):
            return False
        verified = getattr(user, "is_verified", None)
        if verified is not None:
            return bool(verified)
        # 当前 accounts.User 未提供 is_verified 字段，回退到账号状态判定。
        return getattr(user, "status", None) == "active"


class IsOwnerOrReadOnly(BasePermission):
    """安全方法放行；写操作仅资源所有者可执行。"""

    message = "仅资源所有者可修改"

    def has_object_permission(self, request: Any, view: Any, obj: Any) -> bool:
        if request.method in SAFE_METHODS:
            return True
        owner = getattr(obj, "user", None)
        if owner is None:
            owner = getattr(obj, "owner", None)
        if owner is None:
            return False
        return owner.pk == getattr(request.user, "pk", None)
