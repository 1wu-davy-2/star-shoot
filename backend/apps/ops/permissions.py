"""运营域权限：管理员判定。"""
from __future__ import annotations

from typing import Any

from rest_framework.permissions import BasePermission

ADMIN_ROLE = "admin"


class IsAdminRole(BasePermission):
    """仅运营/管理员可访问。

    放行条件（满足其一）：``is_staff`` / ``is_superuser`` / ``role == 'admin'``。
    未登录用户一律拒绝。
    """

    message = "仅管理员可执行该操作"

    @staticmethod
    def is_admin(user: Any) -> bool:
        if not (user and getattr(user, "is_authenticated", False)):
            return False
        if getattr(user, "is_staff", False) or getattr(user, "is_superuser", False):
            return True
        return getattr(user, "role", None) == ADMIN_ROLE

    def has_permission(self, request: Any, view: Any) -> bool:
        return self.is_admin(getattr(request, "user", None))
