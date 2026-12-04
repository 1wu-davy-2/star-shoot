"""资金域 API 序列化器。"""

from decimal import Decimal

from rest_framework import serializers

from .models import Transaction, Wallet, Withdrawal


class WalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wallet
        fields = ("balance", "frozen", "total_income")


class TransactionSerializer(serializers.ModelSerializer):
    type_display = serializers.CharField(source="get_type_display", read_only=True)
    created_at = serializers.DateTimeField(
        format="%Y-%m-%d %H:%M:%S", read_only=True
    )

    class Meta:
        model = Transaction
        fields = (
            "id",
            "type",
            "type_display",
            "amount",
            "balance_after",
            "description",
            "order_id",
            "created_at",
        )


class WithdrawalSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    created_at = serializers.DateTimeField(
        format="%Y-%m-%d %H:%M:%S", read_only=True
    )
    handled_at = serializers.DateTimeField(
        format="%Y-%m-%d %H:%M:%S", read_only=True
    )

    class Meta:
        model = Withdrawal
        fields = (
            "id",
            "amount",
            "alipay_real_name",
            "alipay_account",
            "status",
            "status_display",
            "handled_at",
            "note",
            "created_at",
        )


class WithdrawalCreateSerializer(serializers.Serializer):
    """提现申请入参。

    金额规则与前端一致：最低 50 元，且必须是 50 的整数倍
    （避免出现 63.27 这类无法打款的零碎金额）。
    """

    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("50.00")
    )

    def validate_amount(self, value):
        from .constants import WITHDRAW_MIN_AMOUNT, WITHDRAW_STEP

        amount = value.quantize(Decimal("0.01"))
        if amount < WITHDRAW_MIN_AMOUNT:
            raise serializers.ValidationError(
                f"最低提现金额为 {int(WITHDRAW_MIN_AMOUNT)} 元"
            )
        if amount % WITHDRAW_STEP != 0:
            raise serializers.ValidationError(
                f"提现金额必须为 {int(WITHDRAW_STEP)} 的整数倍"
            )
        return amount


class WithdrawalReviewSerializer(serializers.Serializer):
    note = serializers.CharField(required=False, allow_blank=True, default="")


class AdminWithdrawalSerializer(serializers.ModelSerializer):
    """管理端提现列表：附带达人昵称/手机号，便于运营核对。"""

    status_display = serializers.CharField(source="get_status_display", read_only=True)
    created_at = serializers.DateTimeField(format="%Y-%m-%d %H:%M:%S", read_only=True)
    handled_at = serializers.DateTimeField(format="%Y-%m-%d %H:%M:%S", read_only=True)
    user_name = serializers.SerializerMethodField()
    user_phone = serializers.SerializerMethodField()

    class Meta:
        model = Withdrawal
        fields = (
            "id",
            "user",
            "user_name",
            "user_phone",
            "amount",
            "alipay_real_name",
            "alipay_account",
            "status",
            "status_display",
            "handled_at",
            "note",
            "created_at",
        )

    def get_user_name(self, obj):
        user = obj.user
        profile = getattr(user, "profile", None)
        nickname = getattr(profile, "nickname", "") if profile is not None else ""
        return nickname or getattr(user, "username", "") or str(user.pk)

    def get_user_phone(self, obj):
        return getattr(obj.user, "phone", "") or ""
