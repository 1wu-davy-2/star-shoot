from django.apps import AppConfig


class CommunityConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.community"
    label = "community"
    verbose_name = "社区论坛"

    def ready(self):
        # 注册 order_completed 信号接收器；signals 内部做了容错，
        # tasks app 未安装或信号未定义时不会抛异常。
        from . import signals  # noqa: F401
