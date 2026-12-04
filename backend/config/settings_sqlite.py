"""本地快速验证用配置：仅用于生成迁移、跑单元测试，不用于生产。

用法：
    set DJANGO_SETTINGS_MODULE=config.settings_sqlite
    python manage.py makemigrations
    python manage.py migrate
    python manage.py test

生产/联调一律使用 config.settings（MariaDB）。
"""
from .settings import *  # noqa: F401,F403

# 本地调试默认开启 DEBUG：验证码等演示接口会回传验证码便于联调。
# 生产/联调一律使用 config.settings（DEBUG 由环境变量控制）。
DEBUG = True

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",  # noqa: F405
    }
}

# 本地验证时同步执行 Celery 任务（订单完成 → 社区自动发帖 → 佣金结算），
# 无需启动 Redis / worker。生产环境必须使用异步 worker。
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = False

# 本地验证不依赖 Redis：短信验证码改用 Django 内存缓存。
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "starpick-local",
    }
}
