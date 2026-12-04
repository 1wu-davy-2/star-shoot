"""资金域路由。

挂载点：/api/v1/wallet/（见 config/urls.py）。
同时兼容带尾斜杠与不带尾斜杠两种写法。
"""
from django.urls import re_path

from . import views

app_name = "wallet"

urlpatterns = [
    re_path(r"^$", views.WalletView.as_view(), name="wallet"),
    re_path(
        r"^transactions/?$",
        views.TransactionListView.as_view(),
        name="transaction-list",
    ),
    re_path(
        r"^withdrawals/?$",
        views.WithdrawalListCreateView.as_view(),
        name="withdrawal-list",
    ),
    re_path(
        r"^admin/withdrawals/?$",
        views.AdminWithdrawalListView.as_view(),
        name="admin-withdrawal-list",
    ),
    re_path(
        r"^withdrawals/(?P<pk>\d+)/approve/?$",
        views.ApproveWithdrawalView.as_view(),
        name="withdrawal-approve",
    ),
    re_path(
        r"^withdrawals/(?P<pk>\d+)/reject/?$",
        views.RejectWithdrawalView.as_view(),
        name="withdrawal-reject",
    ),
]
