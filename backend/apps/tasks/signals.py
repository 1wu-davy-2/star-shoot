"""任务域对外事件。

其它域（社区自动发帖 / 钱包结算 / 等级升级）通过接收这些信号解耦，
不需要反向 import 本 app 的具体视图或模型类。
"""
import django.dispatch

# 订单完成时发送，签名：order_completed.send(sender=Order, order=order)
# community app 与 wallet app 使用完全相同的 signal 名与 `order` 关键字参数。
order_completed = django.dispatch.Signal()
