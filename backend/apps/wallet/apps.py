from django.apps import AppConfig


class WalletConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.wallet"
    verbose_name = "钱包与资金"

    def ready(self):
        # 注册订单完成信号接收器；signals 模块内部已做容错处理。
        from . import signals  # noqa: F401
