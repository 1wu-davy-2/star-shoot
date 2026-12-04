"""资金域 API：钱包概览、资金流水、提现申请与管理员审核。

全部返回统一响应结构 ``{code, message, data}``：
- 成功路径使用 common.responses.success；
- 业务异常抛出 BizError，由全局异常处理器转成统一结构；
- 分页接口直接使用 StandardPagination.get_paginated_response（已包裹统一结构）。
"""

from decimal import Decimal

from django.db.models import Sum
from django.shortcuts import get_object_or_404
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.views import APIView

from common.pagination import StandardPagination
from common.responses import success

from .constants import TXN_TYPE, WITHDRAW_STATUS
from .models import Transaction, Withdrawal
from .serializers import (
    AdminWithdrawalSerializer,
    TransactionSerializer,
    WalletSerializer,
    WithdrawalCreateSerializer,
    WithdrawalReviewSerializer,
    WithdrawalSerializer,
)
from .services import (
    approve_withdrawal,
    create_withdrawal,
    get_or_create_wallet,
)


class IsAdminRole(BasePermission):
    """管理端权限：is_staff / is_superuser 或 role=admin 之一成立即放行。"""

    message = "仅管理员可执行该操作"

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and getattr(user, "is_authenticated", False)
            and (
                getattr(user, "is_staff", False)
                or getattr(user, "is_superuser", False)
                or getattr(user, "role", None) == "admin"
            )
        )


class WalletView(APIView):
    """GET /wallet：余额与统计。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        wallet = get_or_create_wallet(request.user)

        withdrawn = Transaction.objects.filter(
            wallet=wallet, type="withdraw"
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        pending_amount = Withdrawal.objects.filter(
            user=request.user, status="pending"
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        data = WalletSerializer(wallet).data
        data["statistics"] = {
            "total_income": str(wallet.total_income),
            "frozen": str(wallet.frozen),
            "total_withdrawn": str(withdrawn),
            "pending_withdraw_amount": str(pending_amount),
            "transaction_count": Transaction.objects.filter(wallet=wallet).count(),
            "withdrawal_count": Withdrawal.objects.filter(user=request.user).count(),
        }
        return success(data)


class TransactionListView(APIView):
    """GET /wallet/transactions：分页账单，支持 ?type= 过滤。"""

    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination

    def get(self, request):
        wallet = get_or_create_wallet(request.user)
        queryset = wallet.transactions.all()

        txn_type = request.query_params.get("type")
        if txn_type in TXN_TYPE:
            queryset = queryset.filter(type=txn_type)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = TransactionSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class WithdrawalListCreateView(APIView):
    """GET/POST /wallet/withdrawals：我的提现记录 / 申请提现。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = Withdrawal.objects.filter(user=request.user)
        return success(WithdrawalSerializer(queryset, many=True).data)

    def post(self, request):
        serializer = WithdrawalCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        withdrawal = create_withdrawal(
            request.user, serializer.validated_data["amount"]
        )
        return success(
            WithdrawalSerializer(withdrawal).data, message="提现申请已提交"
        )


class AdminWithdrawalListView(APIView):
    """GET /wallet/admin/withdrawals  管理端提现审核列表。

    支持 ?status=pending|paid|rejected 过滤，按创建时间倒序。
    """

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        queryset = Withdrawal.objects.select_related("user").all()

        status = request.query_params.get("status")
        if status in WITHDRAW_STATUS:
            queryset = queryset.filter(status=status)

        data = AdminWithdrawalSerializer(queryset, many=True).data
        summary = {
            "pending_count": Withdrawal.objects.filter(status="pending").count(),
            "pending_amount": str(
                Withdrawal.objects.filter(status="pending").aggregate(
                    total=Sum("amount")
                )["total"]
                or Decimal("0.00")
            ),
        }
        return success({"items": data, "summary": summary})


class WithdrawalReviewView(APIView):
    """管理端审核基类，approved 由子类指定。"""

    permission_classes = [IsAuthenticated, IsAdminRole]
    approved = None

    def post(self, request, pk):
        serializer = WithdrawalReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        withdrawal = get_object_or_404(Withdrawal, pk=pk)
        result = approve_withdrawal(
            withdrawal,
            self.approved,
            note=serializer.validated_data.get("note") or None,
        )
        return success(WithdrawalSerializer(result).data, message="审核完成")


class ApproveWithdrawalView(WithdrawalReviewView):
    """POST /wallet/withdrawals/{id}/approve：通过并打款。"""

    approved = True


class RejectWithdrawalView(WithdrawalReviewView):
    """POST /wallet/withdrawals/{id}/reject：驳回并解冻。"""

    approved = False
