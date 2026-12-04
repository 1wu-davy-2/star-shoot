"""资金域业务服务。

资金安全约定：
1. 所有金额使用 Decimal，统一保留 2 位小数（ROUND_HALF_UP）；
2. 所有涉及余额变更的操作包裹 transaction.atomic；
3. 对钱包/提现单行使用 select_for_update 加行锁，防止并发重复扣款；
4. 订单佣金结算以 order.id 为幂等键，重复触发不会产生第二笔流水；
5. 日志中不记录支付宝账号、实名等敏感信息。
"""

import logging
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone

try:
    from common.exceptions import BizError
except ImportError:  # 兼容 backend 作为包导入时的路径
    from common.exceptions import BizError

from .models import Transaction, Wallet, Withdrawal

logger = logging.getLogger(__name__)

MONEY_QUANT = Decimal("0.01")

_TXN_COMMISSION_IN = "commission_in"
_TXN_WITHDRAW = "withdraw"
_STATUS_PENDING = "pending"
_ALIPAY_STATUS_VERIFIED = "verified"


def _money(value):
    """将任意输入安全转换为 2 位小数的 Decimal 金额。"""
    try:
        return Decimal(str(value)).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    except (TypeError, ValueError, InvalidOperation):
        raise BizError("金额格式异常", code="WALLET_INVALID_AMOUNT")


def _get_order_user(order):
    """从订单上取达人用户，兼容不同接单字段命名。"""
    # tasks.Order 的达人字段为 talent，其余为兼容别名
    for attr in ("talent", "user", "taker", "worker", "assignee", "receiver"):
        user = getattr(order, attr, None)
        if user is not None:
            return user
    raise BizError("订单缺少达人用户信息", code="WALLET_ORDER_USER_MISSING")


def _get_commission_bonus(user):
    """读取 accounts.constants.LEVELS 中的佣金加成，缺失时按 0 处理。"""
    level = getattr(user, "level", None)
    if level is None:
        return Decimal("0")

    try:
        from apps.accounts.constants import LEVELS
    except (ImportError, AttributeError):
        logger.warning("佣金加成配置 LEVELS 不可用，按 0 计算")
        return Decimal("0")

    level_value = getattr(level, "level", level)
    config = None
    if isinstance(LEVELS, dict):
        config = LEVELS.get(level_value)
        if config is None and isinstance(level_value, str):
            try:
                config = LEVELS.get(int(level_value))
            except ValueError:
                pass
        if config is None and isinstance(level_value, int):
            config = LEVELS.get(str(level_value))
    elif isinstance(LEVELS, (list, tuple)):
        for item in LEVELS:
            if isinstance(item, dict) and item.get("level") in (level_value, str(level_value)):
                config = item
                break

    if isinstance(config, dict):
        bonus = config.get("commission_bonus", config.get("bonus", 0))
    elif config is not None:
        bonus = getattr(config, "commission_bonus", config)
    else:
        bonus = getattr(level, "commission_bonus", 0)

    try:
        bonus = Decimal(str(bonus or 0))
    except (TypeError, ValueError, InvalidOperation):
        return Decimal("0")

    # 兼容两种配置写法：18 / 0.18 均表示 18%
    if bonus > Decimal("1"):
        bonus /= Decimal("100")
    return bonus


def _get_verified_alipay(user):
    """获取已实名认证的支付宝账户，未认证则抛业务错误。"""
    try:
        from apps.accounts.models import AlipayAccount
    except (ImportError, AttributeError):
        raise BizError("支付宝实名认证信息暂不可用", code="WALLET_ALIPAY_UNAVAILABLE")

    account = getattr(user, "alipay_account", None)
    if account is None:
        field_names = {field.name for field in AlipayAccount._meta.fields}
        if "user" in field_names:
            account = AlipayAccount.objects.filter(user=user).first()
        elif "owner" in field_names:
            account = AlipayAccount.objects.filter(owner=user).first()

    if account is None or str(getattr(account, "status", "")).lower() != _ALIPAY_STATUS_VERIFIED:
        raise BizError("请先完成支付宝实名认证", code="WALLET_ALIPAY_UNVERIFIED")
    return account


def get_or_create_wallet(user):
    """获取（或创建）用户钱包。"""
    wallet, _ = Wallet.objects.get_or_create(user=user)
    return wallet


@transaction.atomic
def settle_order_commission(order):
    """订单完成结算佣金；以 order.id 为幂等键，重复调用不重复入账。

    返回创建的流水对象；若该订单已结算则返回 None。
    """
    if order is None:
        return None

    user = _get_order_user(order)
    order_key = str(order.id)
    task = getattr(order, "task", None)
    if task is None or getattr(task, "commission", None) is None:
        raise BizError("订单缺少任务佣金信息", code="WALLET_ORDER_COMMISSION_MISSING")

    commission = _money(task.commission)
    if commission < 0:
        raise BizError("任务佣金配置异常", code="WALLET_INVALID_COMMISSION")

    net_amount = (
        commission * (Decimal("1") + _get_commission_bonus(user))
    ).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)

    wallet = get_or_create_wallet(user)
    wallet = Wallet.objects.select_for_update().get(pk=wallet.pk)

    duplicated = Transaction.objects.filter(
        wallet=wallet, type=_TXN_COMMISSION_IN, order_id=order_key
    ).exists()
    if duplicated:
        return None

    wallet.balance += net_amount
    wallet.total_income += net_amount
    wallet.save()

    txn = Transaction.objects.create(
        wallet=wallet,
        type=_TXN_COMMISSION_IN,
        amount=net_amount,
        balance_after=wallet.balance,
        description=f"订单佣金结算（订单 {order_key}）",
        order_id=order_key,
    )
    logger.info("wallet commission settled for order %s", order_key)
    return txn


@transaction.atomic
def create_withdrawal(user, amount):
    """申请提现：校验金额规则与实名，冻结金额并创建待审核提现单。

    金额规则（与前端一致，服务层兜底）：
    - 最低 50 元；
    - 必须是 50 的整数倍。
    """
    from .constants import WITHDRAW_MIN_AMOUNT, WITHDRAW_STEP

    withdraw_amount = _money(amount)
    if withdraw_amount <= 0:
        raise BizError("提现金额必须大于 0", code="WALLET_INVALID_AMOUNT")
    if withdraw_amount < WITHDRAW_MIN_AMOUNT:
        raise BizError(
            f"最低提现金额为 {int(WITHDRAW_MIN_AMOUNT)} 元",
            code="WALLET_AMOUNT_BELOW_MIN",
        )
    if withdraw_amount % WITHDRAW_STEP != 0:
        raise BizError(
            f"提现金额必须为 {int(WITHDRAW_STEP)} 的整数倍",
            code="WALLET_AMOUNT_NOT_STEP",
        )

    account = _get_verified_alipay(user)

    wallet = get_or_create_wallet(user)
    wallet = Wallet.objects.select_for_update().get(pk=wallet.pk)
    if wallet.balance < withdraw_amount:
        raise BizError("钱包余额不足", code="WALLET_INSUFFICIENT_BALANCE")

    wallet.balance -= withdraw_amount
    wallet.frozen += withdraw_amount
    wallet.save()

    withdrawal = Withdrawal.objects.create(
        user=user,
        amount=withdraw_amount,
        alipay_real_name=account.real_name,
        alipay_account=account.alipay_account,
        status=_STATUS_PENDING,
    )
    logger.info("wallet withdrawal requested: id=%s", withdrawal.id)
    return withdrawal


@transaction.atomic
def approve_withdrawal(withdrawal, approved, note=None):
    """管理员审核提现单。

    通过：解冻并核销冻结金额（付款流出），标记 paid，补记提现流水；
    驳回：解冻并退回可用余额，标记 rejected。
    """
    locked = Withdrawal.objects.select_for_update().get(pk=withdrawal.pk)
    if locked.status != _STATUS_PENDING:
        raise BizError("该提现申请已被处理", code="WALLET_WITHDRAWAL_CONFLICT")

    wallet = get_or_create_wallet(locked.user)
    wallet = Wallet.objects.select_for_update().get(pk=wallet.pk)
    amount = _money(locked.amount)

    if wallet.frozen < amount:
        raise BizError("冻结金额异常，无法处理该提现申请", code="WALLET_INVALID_FROZEN")

    if approved:
        wallet.frozen -= amount
        wallet.save()
        locked.status = "paid"
        Transaction.objects.create(
            wallet=wallet,
            type=_TXN_WITHDRAW,
            amount=amount,
            balance_after=wallet.balance,
            description=f"提现打款（申请 {locked.id}）",
            order_id=None,
        )
    else:
        wallet.frozen -= amount
        wallet.balance += amount
        wallet.save()
        locked.status = "rejected"

    locked.handled_at = timezone.now()
    if note:
        locked.note = note
    locked.save()
    logger.info("wallet withdrawal %s: id=%s", locked.status, locked.id)
    return locked
