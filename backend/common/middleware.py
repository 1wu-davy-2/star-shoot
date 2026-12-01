"""请求追踪、日志脱敏与全局异常兜底。"""
from __future__ import annotations

import logging
import re
import time
import uuid
from typing import Any

from django.http import HttpRequest, HttpResponse

from common import request_id_ctx
from common.exceptions import BizError
from common.responses import error

logger = logging.getLogger(__name__)

# 命中这些键的值一律脱敏；手机号无论出现在何处都做掩码。
_SENSITIVE_KEYS = {
    "password", "passwd", "pwd", "token", "access", "refresh", "secret",
    "authorization", "apikey", "api_key", "accesskey", "access_key",
    "idcard", "id_card", "phone", "mobile", "telephone",
}
_PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")


def sanitize(value: Any) -> Any:
    """递归脱敏字典/列表中的敏感字段与字符串中的手机号。"""
    if isinstance(value, dict):
        return {
            key: ("***" if str(key).lower() in _SENSITIVE_KEYS else sanitize(item))
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [sanitize(item) for item in value]
    if isinstance(value, str):
        return _PHONE_RE.sub("***********", value)
    return value


class RequestIDMiddleware:
    """为每个请求分配/透传 X-Request-ID，并写入日志上下文。"""

    def __init__(self, get_response: Any) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.request_id = request_id
        token = request_id_ctx.set(request_id)
        started = time.perf_counter()
        try:
            response = self.get_response(request)
        finally:
            request_id_ctx.reset(token)

        response["X-Request-ID"] = request_id
        logger.info(
            "request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.path,
                "status": getattr(response, "status_code", 0),
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                # 只记录用户主键，不记录任何凭据或请求体。
                "user_id": getattr(getattr(request, "user", None), "pk", None),
            },
        )
        return response


class GlobalExceptionMiddleware:
    """兜底捕获所有异常，返回统一 JSON；绝不把堆栈写到响应里。"""

    def __init__(self, get_response: Any) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        try:
            return self.get_response(request)
        except BizError as exc:
            logger.warning(
                "business error: %s",
                exc.message,
                extra={
                    "request_id": getattr(request, "request_id", request_id_ctx.get()),
                    "biz_code": sanitize(exc.code),
                    "status": exc.status,
                },
            )
            return error(exc.code, exc.message, status=exc.status)
        except Exception:
            # 堆栈只进服务端日志（JsonFormatter 的 exception 字段），不进响应。
            logger.exception(
                "unexpected error",
                extra={"request_id": getattr(request, "request_id", request_id_ctx.get())},
            )
            return error("INTERNAL_ERROR", "服务器内部错误", status=500)
