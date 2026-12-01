"""星拍 StarPick 后端全局配置。

设计约定：
1. 所有可配置项均来自环境变量（.env 由 python-dotenv 载入），不在代码中硬编码密钥。
2. 关键变量在模块导入阶段集中校验，缺失即抛 RuntimeError，实现快速失败。
3. 数据库经 PyMySQL 连接 MariaDB；Redis 作为 Celery broker/result backend。
"""
from __future__ import annotations

import json
import logging
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pymysql
from dotenv import load_dotenv

# --------------------------------------------------------------------------- #
# 基础路径与环境变量
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# 【重要】settings 加载期只允许导入无第三方框架副作用的模块。
# 严禁在此处 import common.exceptions / responses / middleware 等——它们会
# 触发 rest_framework 导入，使 DRF 的 api_settings 在 Django 配置就绪前缓存
# 空配置（表现为全局 JWT 认证配置失效、所有受保护接口返回 403）。
# common/__init__.py 仅依赖 contextvars，导入安全，供日志格式化器使用。
from common import request_id_ctx  # noqa: E402

load_dotenv(BASE_DIR / ".env")

_MISSING_ENV: list[str] = []


def _env(name: str, *, required: bool = True, default: str = "") -> str:
    """读取环境变量；必填项为空时记录到缺失列表，交由下方统一校验。"""
    raw = os.environ.get(name, default)
    value = str(raw).strip() if raw is not None else ""
    if required and not value:
        _MISSING_ENV.append(name)
        return ""
    return value


def _env_any(*names: str, required: bool = True, default: str = "") -> str:
    """按优先级读取多个变量名，兼容部署侧不同的命名习惯。"""
    for name in names:
        raw = os.environ.get(name)
        if raw is not None and str(raw).strip():
            return str(raw).strip()
    if required:
        _MISSING_ENV.append(names[0])
    return default


def _redis_url() -> str:
    """由 REDIS_HOST/REDIS_PORT/REDIS_PASSWORD 拼出 URL（兼容 compose 配置）。"""
    host = os.environ.get("REDIS_HOST", "127.0.0.1").strip()
    port = os.environ.get("REDIS_PORT", "6379").strip()
    password = os.environ.get("REDIS_PASSWORD", "").strip()
    auth = f":{password}@" if password else ""
    return f"redis://{auth}{host}:{port}/0"


SECRET_KEY = _env_any("SECRET_KEY", "DJANGO_SECRET_KEY")
JWT_SECRET_KEY = _env("JWT_SECRET_KEY")

DB_HOST = _env("DB_HOST")
DB_PORT = _env("DB_PORT", required=False, default="3306")
DB_NAME = _env("DB_NAME")
DB_USER = _env("DB_USER")
DB_PASSWORD = _env("DB_PASSWORD")

# 优先使用 REDIS_URL；compose 若用拆分变量则按其拼装。
_redis_from_url = _env_any("REDIS_URL", required=False)
if _redis_from_url:
    REDIS_URL = _redis_from_url
elif os.environ.get("REDIS_HOST"):
    REDIS_URL = _redis_url()
else:
    _MISSING_ENV.append("REDIS_URL")
    REDIS_URL = ""

DEBUG = _env("DEBUG", required=False, default="false").lower() in {"1", "true", "yes", "on"}
ALLOWED_HOSTS = [
    host.strip()
    for host in _env_any(
        "ALLOWED_HOSTS", "DJANGO_ALLOWED_HOSTS", required=False, default="localhost,127.0.0.1"
    ).split(",")
    if host.strip()
]

# CORS 只接受显式来源，禁止通配符。
CORS_ORIGINS_RAW = _env("CORS_ALLOWED_ORIGINS")
CORS_ALLOWED_ORIGINS = [
    origin.strip().rstrip("/") for origin in CORS_ORIGINS_RAW.split(",") if origin.strip()
]
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = True

# 集中校验：缺失关键变量或取值非法时立即失败，带上明确的变量名。
if _MISSING_ENV:
    raise RuntimeError("缺失必需的环境变量: " + ", ".join(sorted(set(_MISSING_ENV))))
if not CORS_ALLOWED_ORIGINS or "*" in CORS_ALLOWED_ORIGINS:
    raise RuntimeError("CORS_ALLOWED_ORIGINS 必须为显式来源列表，禁止通配符 '*'")
try:
    DB_PORT_INT = int(DB_PORT)
except ValueError as exc:  # pragma: no cover - 配置错误直接失败
    raise RuntimeError(f"DB_PORT 必须为数字，当前值: {DB_PORT!r}") from exc

# --------------------------------------------------------------------------- #
# Django 基础
# --------------------------------------------------------------------------- #
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # 第三方
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",  # 刷新令牌黑名单（服务端失效）
    "corsheaders",
    "drf_spectacular",
    # 业务应用（由各业务 agent 并行创建，此处仅声明）
    "apps.accounts.apps.AccountsConfig",
    "apps.tasks.apps.TasksConfig",
    "apps.community.apps.CommunityConfig",
    "apps.wallet.apps.WalletConfig",
    "apps.ops.apps.OpsConfig",
    "apps.chat.apps.ChatConfig",
]

MIDDLEWARE = [
    # 请求 ID 置于最外层，保证异常响应也带上 X-Request-ID
    "common.middleware.RequestIDMiddleware",
    "common.middleware.GlobalExceptionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "accounts.User"

# --------------------------------------------------------------------------- #
# 数据库：MariaDB via PyMySQL
# --------------------------------------------------------------------------- #
pymysql.install_as_MySQLdb()

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": DB_NAME,
        "USER": DB_USER,
        "PASSWORD": DB_PASSWORD,
        "HOST": DB_HOST,
        "PORT": DB_PORT_INT,
        "OPTIONS": {
            "charset": "utf8mb4",
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}

# --------------------------------------------------------------------------- #
# DRF / SimpleJWT / Spectacular
# --------------------------------------------------------------------------- #
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_PAGINATION_CLASS": "common.pagination.StandardPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": [],
    "EXCEPTION_HANDLER": "common.exceptions.custom_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "SIGNING_KEY": JWT_SECRET_KEY,
    "VERIFYING_KEY": None,
    "ALGORITHM": "HS256",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "星拍 StarPick API",
    "DESCRIPTION": "星拍寄拍平台 REST API 文档",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# --------------------------------------------------------------------------- #
# Celery（broker / result backend 均走 Redis）
# --------------------------------------------------------------------------- #
CELERY_BROKER_URL = _env_any("CELERY_BROKER_URL", required=False, default="") or REDIS_URL
CELERY_RESULT_BACKEND = (
    _env_any("CELERY_RESULT_BACKEND", required=False, default="") or REDIS_URL
)
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "Asia/Shanghai"
CELERY_TASK_TRACK_STARTED = True
CELERY_RESULT_EXPIRES = 86400

# --------------------------------------------------------------------------- #
# 结构化 JSON 日志（含敏感字段脱敏兜底）
# --------------------------------------------------------------------------- #
_SENSITIVE_KEYS = {
    "password", "passwd", "pwd", "token", "access", "refresh", "secret",
    "authorization", "apikey", "api_key", "accesskey", "access_key",
    "idcard", "id_card", "phone", "mobile", "telephone",
}


class JsonFormatter(logging.Formatter):
    """把日志记录序列化为单行 JSON，并对敏感信息做兜底脱敏。"""

    _KV_RE = re.compile(
        r"(?i)\b(password|passwd|pwd|token|secret|authorization|api[_-]?key|"
        r"access[_-]?key|id[_-]?card|phone|mobile)\b\s*[:=]\s*([^\s,;}\]]+)"
    )
    _PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
    _RESERVED = {
        "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
        "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
        "created", "msecs", "relativeCreated", "thread", "threadName",
        "processName", "process", "taskName",
    }

    @classmethod
    def _sanitize(cls, value: Any) -> Any:
        """递归脱敏：字典键命中敏感词整值置为 ***，字符串中掩码手机号与 key=value。"""
        if isinstance(value, str):
            text = cls._KV_RE.sub(lambda m: f"{m.group(1)}=***", value)
            return cls._PHONE_RE.sub("***********", text)
        if isinstance(value, dict):
            return {
                key: ("***" if str(key).lower() in _SENSITIVE_KEYS else cls._sanitize(val))
                for key, val in value.items()
            }
        if isinstance(value, (list, tuple)):
            return [cls._sanitize(item) for item in value]
        return value

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": self._sanitize(record.getMessage()),
            "request_id": getattr(record, "request_id", None) or request_id_ctx.get(),
        }
        if record.exc_info:
            payload["exception"] = self._sanitize(self.formatException(record.exc_info))
        for key, value in record.__dict__.items():
            if key not in self._RESERVED and key not in payload:
                payload[key] = self._sanitize(value)
        return json.dumps(payload, ensure_ascii=False, default=str)


LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"()": "config.settings.JsonFormatter"}},
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
            "stream": "ext://sys.stdout",
        }
    },
    "root": {
        "handlers": ["console"],
        "level": _env("LOG_LEVEL", required=False, default="INFO").upper(),
    },
}
