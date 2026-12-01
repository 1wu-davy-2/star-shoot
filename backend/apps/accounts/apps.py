from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.accounts'
    verbose_name = '用户与账户'

    def ready(self):
        # 不在 ready 中创建/写入数据（等级配置见 constants.py，seed 由脚本负责）。
        # 仅注册订单完成信号接收器：累加完成单数 + 重算 1-9 级。
        from . import signals  # noqa: F401
