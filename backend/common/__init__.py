"""星拍 StarPick 后端公共模块。

对外提供的轻量上下文：``request_id_ctx`` 用于把当前请求 ID 注入日志上下文，
由 RequestIDMiddleware 设置、日志 JsonFormatter 读取，避免层层透传参数。
"""
from __future__ import annotations

from contextvars import ContextVar

# 当前请求的追踪 ID；默认 "-" 表示请求上下文之外。
request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

__all__ = ["request_id_ctx"]
