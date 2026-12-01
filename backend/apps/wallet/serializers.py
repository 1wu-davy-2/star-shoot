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
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.01")
    )


class WithdrawalReviewSerializer(serializers.Serializer):
    note = serializers.CharField(required=False, allow_blank=True, default="")
