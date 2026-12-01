from decimal import Decimal

from django.conf import settings
from django.db import models

try:
    from common.models import TimeStampedModel
except ImportError:  # 兼容 backend 作为包导入时的路径
    from common.models import TimeStampedModel

from .constants import TXN_TYPE, WITHDRAW_STATUS


class Wallet(TimeStampedModel):
    """用户钱包：可用余额、冻结金额与累计收入。"""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wallet",
        verbose_name="用户",
    )
    balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="可用余额",
    )
    frozen = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="冻结金额",
    )
    total_income = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="累计收入",
    )

    class Meta:
        verbose_name = "钱包"
        verbose_name_plural = "钱包"

    def __str__(self):
        return f"Wallet<{self.user_id}>"


class Transaction(models.Model):
    """资金流水账，每笔资金变动均留痕。"""

    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.CASCADE,
        related_name="transactions",
        verbose_name="钱包",
    )
    type = models.CharField(
        max_length=32, choices=TXN_TYPE.items(), db_index=True, verbose_name="流水类型"
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="金额")
    balance_after = models.DecimalField(
        max_digits=12, decimal_places=2, verbose_name="变动后余额"
    )
    description = models.CharField(
        max_length=255, blank=True, default="", verbose_name="说明"
    )
    order_id = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        db_index=True,
        verbose_name="关联订单ID",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["wallet", "created_at"], name="idx_wallet_txn_created"
            ),
        ]
        verbose_name = "资金流水"
        verbose_name_plural = "资金流水"

    def __str__(self):
        return f"Transaction<{self.id} {self.type} {self.amount}>"


class Withdrawal(TimeStampedModel):
    """提现申请单。"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="withdrawals",
        verbose_name="用户",
    )
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, verbose_name="提现金额"
    )
    alipay_real_name = models.CharField(max_length=64, verbose_name="支付宝实名")
    alipay_account = models.CharField(max_length=128, verbose_name="支付宝账号")
    status = models.CharField(
        max_length=16,
        choices=WITHDRAW_STATUS.items(),
        default="pending",
        db_index=True,
        verbose_name="状态",
    )
    handled_at = models.DateTimeField(
        null=True, blank=True, verbose_name="审核/处理时间"
    )
    note = models.TextField(blank=True, default="", verbose_name="备注")

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["user", "status"], name="idx_wd_user_status"
            ),
        ]
        verbose_name = "提现申请"
        verbose_name_plural = "提现申请"

    def __str__(self):
        return f"Withdrawal<{self.id} {self.status} {self.amount}>"
