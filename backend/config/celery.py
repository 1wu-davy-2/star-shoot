"""Celery 兼容导出模块。

Celery 应用本体定义在 backend/celery_app.py（便于独立 CLI 启动）；
本模块让 Django 侧可按 ``from config import celery_app`` 的约定引用。
"""
from __future__ import annotations

from celery_app import app as celery_app

# 兼容 `celery -A config` 与 `celery -A config.celery` 两种启动方式。
app = celery_app

__all__ = ["app", "celery_app"]
