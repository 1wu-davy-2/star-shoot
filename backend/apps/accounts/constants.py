"""接单等级（1-9 级）配置与工具函数。

阈值/权益为初版建议值，与系统设计文档保持一致。
等级按达人累计完成订单数自动升级，commission_bonus 为佣金加成比例
（0.02 表示 +2%）。
"""

from decimal import Decimal

# 每级: level, name, min_orders, max_orders(None 表示无上限), benefits, commission_bonus
LEVELS = [
    {
        'level': 1,
        'name': '新人',
        'min_orders': 0,
        'max_orders': 4,
        'benefits': '基础报名，每日最多 3 次',
        'commission_bonus': Decimal('0.00'),
    },
    {
        'level': 2,
        'name': '试用',
        'min_orders': 5,
        'max_orders': 14,
        'benefits': '每日报名 5 次，可接普通任务',
        'commission_bonus': Decimal('0.02'),
    },
    {
        'level': 3,
        'name': '熟练',
        'min_orders': 15,
        'max_orders': 29,
        'benefits': '每日报名 8 次，开放中等佣金任务',
        'commission_bonus': Decimal('0.04'),
    },
    {
        'level': 4,
        'name': '骨干',
        'min_orders': 30,
        'max_orders': 49,
        'benefits': '报名不限次，优先派单',
        'commission_bonus': Decimal('0.06'),
    },
    {
        'level': 5,
        'name': '资深',
        'min_orders': 50,
        'max_orders': 79,
        'benefits': '专属任务池，优先结算',
        'commission_bonus': Decimal('0.08'),
    },
    {
        'level': 6,
        'name': '金牌',
        'min_orders': 80,
        'max_orders': 119,
        'benefits': '高佣金任务优先邀约',
        'commission_bonus': Decimal('0.10'),
    },
    {
        'level': 7,
        'name': '钻石',
        'min_orders': 120,
        'max_orders': 179,
        'benefits': '商家定向邀约，专属客服',
        'commission_bonus': Decimal('0.12'),
    },
    {
        'level': 8,
        'name': '皇冠',
        'min_orders': 180,
        'max_orders': 259,
        'benefits': '任务内测资格，主页推荐',
        'commission_bonus': Decimal('0.15'),
    },
    {
        'level': 9,
        'name': '殿堂',
        'min_orders': 260,
        'max_orders': None,
        'benefits': '全站最高优先级，联合活动共创',
        'commission_bonus': Decimal('0.18'),
    },
]

LEVEL_BY_NUMBER = {item['level']: item for item in LEVELS}


def get_level_by_orders(completed_orders):
    """根据累计完成订单数返回对应的等级配置字典。"""
    orders = int(completed_orders or 0)
    matched = LEVELS[0]
    for item in LEVELS:
        if orders >= item['min_orders']:
            matched = item
        else:
            break
    return matched
