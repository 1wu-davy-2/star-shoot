from django.apps import AppConfig


class TasksConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.tasks'
    label = 'tasks'
    verbose_name = '任务与订单'

    def ready(self):
        # 注册信号接收者（社区自动发帖、资金结算、等级升级等域通过 signal 解耦）
        from . import signals  # noqa: F401

        # 兼容其它 app 以 `tasks.signals` 短路径引用本信号：
        # 本 app 的 Django 路径是 apps.tasks，而 community 等使用 tasks.signals。
        # 注册别名确保接收方拿到的是同一个 Signal 实例，自动发帖才能正常工作。
        import sys

        package = sys.modules.get('apps.tasks')
        if package is not None:
            sys.modules.setdefault('tasks', package)
        sys.modules.setdefault('tasks.signals', signals)
