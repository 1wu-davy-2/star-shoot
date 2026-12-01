"""Gunicorn 运行配置：日志输出到 stdout，便于容器日志采集。"""
from __future__ import annotations

import os

bind = os.environ.get("GUNICORN_BIND", "0.0.0.0:8000")
workers = int(os.environ.get("WEB_CONCURRENCY", os.cpu_count() or 2))
threads = 2
worker_class = "gthread"
timeout = 120
graceful_timeout = 30
keepalive = 5

# "-" 表示标准输出/标准错误。
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info").lower()
capture_output = True
