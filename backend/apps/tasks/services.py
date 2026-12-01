"""订单状态机服务层。

所有状态变更都收敛到这里，保证：
1. 流转合法性统一校验；
2. 每一次流转都写入 OrderTimeline 留痕；
3. 订单完成时只发出 order_completed 信号，由 wallet / community 域自行监听结算与发帖。
"""
from django.db import transaction
from django.utils import timezone

from common.exceptions import BizError

from .constants import ORDER_STATUS, ORDER_TRANSITIONS
from .models import Order, OrderTimeline
from .signals import order_completed

# 发货信息长度上限（与 Order.ship_no / ship_company 字段保持一致）
MAX_SHIP_NO_LENGTH = 128
MAX_SHIP_COMPANY_LENGTH = 64


def status_label(status):
    """取状态中文名，仅用于错误信息。"""
    return dict(ORDER_STATUS.choices).get(status, str(status))


def can_transition(order, to_status):
    """判断当前订单是否可以流转到目标状态。"""
    return to_status in ORDER_TRANSITIONS.get(order.status, ())


@transaction.atomic
def transition_order(order, to_status, operator=None, note=''):
    """校验状态机合法性、更新订单状态并写入 OrderTimeline。

    :param order: Order 实例
    :param to_status: ORDER_STATUS 中的目标值
    :param operator: 操作人 User 实例（可为空）
    :param note: 操作说明，写入轨迹
    :return: 更新后的 order
    :raises BizError: 流转非法或状态未变化
    """
    from_status = order.status
    if from_status == to_status:
        raise BizError('订单状态未发生变化')

    if to_status not in ORDER_TRANSITIONS.get(from_status, ()):
        raise BizError(
            '订单状态不允许从「%s」变更为「%s」'
            % (status_label(from_status), status_label(to_status))
        )

    order.status = to_status
    order.save()

    OrderTimeline.objects.create(
        order=order,
        from_status=from_status,
        to_status=to_status,
        operator=operator,
        note=note or '',
    )
    return order


@transaction.atomic
def create_order_from_application(application, operator=None, note='商家派单'):
    """报名通过后创建订单：先记录 applied 起点，再流转至 selected（已派单）。"""
    order = Order.objects.create(
        task=application.task,
        talent=application.user,
        application=application,
        status=ORDER_STATUS.APPLIED,
    )
    OrderTimeline.objects.create(
        order=order,
        from_status='',
        to_status=ORDER_STATUS.APPLIED,
        operator=operator,
        note='报名通过，生成订单',
    )
    return transition_order(order, ORDER_STATUS.SELECTED, operator=operator, note=note)


@transaction.atomic
def ship_order(order, ship_no='', ship_company='', operator=None, note='商家已发货'):
    """selected -> shipped，记录发货单号与快递公司。

    单号与快递公司均为必填；已填写过单号的订单不允许重复提交，
    给出明确业务码，避免前端只能看到一句状态机文案。
    """
    ship_no = (ship_no or '').strip()
    ship_company = (ship_company or '').strip()

    if not ship_no:
        raise BizError('请填写发货单号', code='SHIP_NO_REQUIRED')
    if len(ship_no) > MAX_SHIP_NO_LENGTH:
        raise BizError('发货单号最长 %d 位' % MAX_SHIP_NO_LENGTH, code='SHIP_NO_TOO_LONG')
    if not ship_company:
        raise BizError('请填写快递公司', code='SHIP_COMPANY_REQUIRED')
    if len(ship_company) > MAX_SHIP_COMPANY_LENGTH:
        raise BizError(
            '快递公司名称最长 %d 位' % MAX_SHIP_COMPANY_LENGTH,
            code='SHIP_COMPANY_TOO_LONG',
        )
    if order.ship_no:
        raise BizError('该订单已填写发货单号，请勿重复提交', code='SHIP_INFO_EXISTS')
    if order.status != ORDER_STATUS.SELECTED:
        raise BizError(
            '仅「%s」状态的订单可以发货' % status_label(ORDER_STATUS.SELECTED),
            code='ORDER_STATUS_INVALID',
        )

    order.ship_no = ship_no
    order.ship_company = ship_company
    order.save()
    return transition_order(order, ORDER_STATUS.SHIPPED, operator=operator, note=note)


@transaction.atomic
def start_shooting(order, operator=None, note='达人已收货，开始拍摄'):
    """shipped -> shooting。"""
    return transition_order(order, ORDER_STATUS.SHOOTING, operator=operator, note=note)


@transaction.atomic
def advance_on_submit(order, images, operator=None, note='达人提交成片'):
    """shooting -> submitted，保存成片图片与提交时间。"""
    order.submitted_images = images or []
    order.submitted_at = timezone.now()
    order.save()
    return transition_order(order, ORDER_STATUS.SUBMITTED, operator=operator, note=note)


@transaction.atomic
def mark_returned(order, return_no='', operator=None, note='达人已寄回商品'):
    """submitted -> returning，记录寄回单号。"""
    order.return_no = return_no or order.return_no
    order.save()
    return transition_order(order, ORDER_STATUS.RETURNING, operator=operator, note=note)


def complete_order(order, operator=None, note='商家确认收货，订单完成'):
    """returning -> completed，写入完成时间并发出 order_completed 信号。

    资金结算由 wallet 域监听信号完成，本 app 不直接依赖 wallet。
    信号在事务提交后发送，避免接收方读到未提交数据。
    """
    with transaction.atomic():
        order.completed_at = timezone.now()
        order.save()
        transition_order(order, ORDER_STATUS.COMPLETED, operator=operator, note=note)

    order_completed.send(sender=Order, order=order)
    return order
