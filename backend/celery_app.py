"""Celery 应用入口。

启动方式（在 backend 目录下）：
    celery -A celery_app worker -l info

broker / result backend 通过 config.settings 中的 CELERY_BROKER_URL、
CELERY_RESULT_BACKEND 注入，二者均来自环境变量 REDIS_URL。
"""
from __future__ import annotations

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("starpick")

# 从 Django settings 读取所有 CELERY_* 配置（含 Redis broker/backend）。
app.config_from_object("django.conf:settings", namespace="CELERY")

# 自动发现四个业务 app 下的 tasks.py。
app.autodiscover_tasks(
    [
        "apps.accounts",
        "apps.tasks",
        "apps.community",
        "apps.wallet",
    ]
)
