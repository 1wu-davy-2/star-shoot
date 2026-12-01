"""星拍 StarPick 根 URL 配置。

- /health/ 存活探针（进程正常即返回 200）
- /ready/  就绪探针（检查 MariaDB 与 Redis 依赖）
- /api/schema/ 与 /api/docs/ OpenAPI 文档
- /api/v1/<业务域>/ 四个业务应用路由
"""
from __future__ import annotations

from django.conf import settings
from django.db import connection
from django.http import HttpRequest
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from common.responses import error, success


def health(request: HttpRequest):
    """存活检查：不访问外部依赖。"""
    return success({"status": "ok"})


def ready(request: HttpRequest):
    """就绪检查：数据库与 Redis 均可用才返回 200。"""
    checks: dict[str, str] = {}
    try:
        connection.ensure_connection()
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "unavailable"

    try:
        import redis

        client = redis.from_url(
            settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1
        )
        client.ping()
        checks["redis"] = "ok"
    except Exception:
        checks["redis"] = "unavailable"

    if all(status == "ok" for status in checks.values()):
        return success(checks, message="ready")
    return error(
        "DEPENDENCY_UNAVAILABLE",
        "依赖服务不可用",
        status=503,
        data=checks,
    )


urlpatterns = [
    path("health/", health, name="health"),
    path("api/v1/health/", health, name="api-health"),  # 兼容 compose 探针路径
    path("ready/", ready, name="ready"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="api-docs"),
    path("api/v1/accounts/", include("apps.accounts.urls")),
    path("api/v1/tasks/", include("apps.tasks.urls")),
    path("api/v1/community/", include("apps.community.urls")),
    path("api/v1/wallet/", include("apps.wallet.urls")),
    path("api/v1/ops/", include("apps.ops.urls")),
    path("api/v1/chat/", include("apps.chat.urls")),
]
