"""统一响应封装：所有接口返回 ``{code, message, data}`` 结构。"""
from __future__ import annotations

from typing import Any

from django.http import JsonResponse

SUCCESS_CODE = 0
_UNSET = object()


def success(
    data: Any = None,
    message: str = "success",
    *,
    code: int = SUCCESS_CODE,
    status: int = 200,
) -> JsonResponse:
    """业务成功响应。``code`` 为 0 表示成功。"""
    return JsonResponse(
        {"code": code, "message": message, "data": data},
        status=status,
        json_dumps_params={"ensure_ascii": False},
    )


def error(
    code_or_message: Any = None,
    message_or_code: Any = None,
    *,
    code: Any = None,
    message: Any = None,
    status: Any = _UNSET,
    data: Any = None,
) -> JsonResponse:
    """业务失败响应，统一返回 ``{code, message, data}``。

    同时兼容三种调用形态（业务模块写法不完全一致）：

    * ``error("ERR_CODE", "错误消息")``
    * ``error(code="ERR_CODE", message="错误消息", status=400)``
    * ``error("错误消息", code=400)`` —— 此时数字 code 兼作 HTTP 状态码
    """
    if code is None:
        # 未给出关键字 code：两个位置参数按 (code, message) 解释。
        if code_or_message is not None:
            code = code_or_message
        if message is None:
            message = message_or_code
    else:
        # 给出关键字 code：首个位置参数按 message 解释。
        if message is None:
            message = code_or_message if code_or_message is not None else message_or_code

    if message is None:
        message = ""
    if status is _UNSET:
        status = code if isinstance(code, int) else 400

    return JsonResponse(
        {"code": str(code) if code is not None else "ERROR", "message": str(message), "data": data},
        status=int(status),
        json_dumps_params={"ensure_ascii": False},
    )
