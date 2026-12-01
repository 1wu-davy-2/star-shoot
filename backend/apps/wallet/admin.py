from django.contrib import admin

from .models import Transaction, Wallet, Withdrawal


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ("user", "balance", "frozen", "total_income")
    readonly_fields = ("balance", "frozen", "total_income")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("wallet", "type", "amount", "balance_after", "order_id")
    list_filter = ("type",)
    readonly_fields = ("amount", "balance_after")


@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ("user", "amount", "status", "handled_at", "alipay_real_name")
    list_filter = ("status",)
    readonly_fields = ("amount", "alipay_real_name", "alipay_account")
