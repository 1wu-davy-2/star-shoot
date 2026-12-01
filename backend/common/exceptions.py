"""业务异常与 DRF 异常统一转换。"""
from __future__ import annotations

from typing import Any

from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.response import Response


class BizError(Exception):
    """业务异常：携带业务码、可读消息与 HTTP 状态码。

    用法：``raise BizError("余额不足", code="WALLET_INSUFFICIENT", status=400)``
    由 GlobalExceptionMiddleware 捕获并转成统一 JSON 响应。
    """

    def __init__(self, message: str, code: str = "BIZ_ERROR", status: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status = status

    def __str__(self) -> str:
        return f"[{self.code}] {self.message} (status={self.status})"


def _first_message(detail: Any) -> str:
    """从 DRF 校验错误详情中提取一条可读消息。"""
    if isinstance(detail, dict):
        for value in detail.values():
            return _first_message(value)
        return "参数校验失败"
    if isinstance(detail, (list, tuple)):
        return _first_message(detail[0]) if detail else "参数校验失败"
    return str(detail)


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """DRF 异常处理器：把框架异常转成 ``{code, message, data}``。

    返回 None 表示不由本处理器处理，DRF 会继续抛出并由
    GlobalExceptionMiddleware 兜底（保证不泄露堆栈）。
    """
    if isinstance(exc, BizError):
        return Response(
            {"code": exc.code, "message": exc.message, "data": None},
            status=exc.status,
        )

    if isinstance(exc, ValidationError):
        return Response(
            {
                "code": "VALIDATION_ERROR",
                "message": _first_message(exc.detail),
                "data": exc.detail,
            },
            status=exc.status_code or 400,
        )

    if isinstance(exc, PermissionDenied):
        return Response(
            {"code": "PERMISSION_DENIED", "message": "无权限执行该操作", "data": None},
            status=exc.status_code or 403,
        )

    if isinstance(exc, APIException):
        detail = getattr(exc, "detail", None)
        return Response(
            {
                "code": "API_ERROR",
                "message": _first_message(detail) if detail is not None else "请求失败",
                "data": None,
            },
            status=exc.status_code or 500,
        )

    return None
