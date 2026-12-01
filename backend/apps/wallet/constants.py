"""资金域常量定义。

所有金额相关计算统一使用 Decimal，禁止引入 float 精度误差。
"""

from decimal import Decimal

# 交易流水类型
TXN_TYPE = {
    "commission_in": "佣金收入",
    "withdraw": "提现",
    "platform_fee": "服务费",
    "refund": "退款",
}

# 提现单状态
WITHDRAW_STATUS = {
    "pending": "待审核",
    "approved": "已通过",
    "rejected": "已驳回",
    "paid": "已打款",
}

# 平台服务费率（结算时从佣金中扣除）
PLATFORM_FEE_RATE = Decimal("0.05")
