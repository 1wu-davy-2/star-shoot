"""用户域业务服务：短信/邮箱验证码、等级重算。"""

import secrets

from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import transaction
import redis

from .constants import get_level_by_orders
from .models import User, UserLevelSnapshot

# 验证码有效期（秒）
SMS_CODE_TTL = 300
# 邮箱验证码与短信共用 TTL / 同一套存储与校验机制。
EMAIL_CODE_TTL = SMS_CODE_TTL
# 同一邮箱两次发送的最小间隔（秒），防止刷接口。
EMAIL_CODE_COOLDOWN = 60
# 演示用固定验证码；生产环境改为调用短信网关生成随机码。
DEMO_SMS_CODE = '888888'

_redis_client = None


def _get_redis():
    """延迟初始化 Redis 客户端（config.settings 提供 REDIS_URL）。"""
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis.from_url(
            settings.REDIS_URL, decode_responses=True,
            socket_connect_timeout=0.5, socket_timeout=0.5,
        )
    return _redis_client


def _redis_or_none():
    """Redis 可用时返回客户端；本地调试未起 Redis 时回退到 Django 缓存。"""
    try:
        client = _get_redis()
        client.ping()
        return client
    except Exception:  # pragma: no cover - 依赖不可用时的降级路径
        return None


def _store_code(key, code, ttl):
    client = _redis_or_none()
    if client is not None:
        try:
            client.set(key, code, ex=ttl)
            return
        except Exception:  # pragma: no cover
            pass
    cache.set(key, code, ttl)


def _load_code(key):
    client = _redis_or_none()
    if client is not None:
        try:
            return client.get(key)
        except Exception:  # pragma: no cover
            pass
    return cache.get(key)


def _drop_code(key):
    client = _redis_or_none()
    if client is not None:
        try:
            client.delete(key)
        except Exception:  # pragma: no cover
            pass
    cache.delete(key)


class CodeRateLimited(Exception):
    """发送过于频繁；retry_after 为建议重试间隔（秒）。"""

    def __init__(self, retry_after):
        super().__init__('验证码发送过于频繁')
        self.retry_after = retry_after


def _sms_key(phone):
    return f'sms:code:{phone}'


def _email_key(email):
    return f'email:code:{email}'


def _email_cooldown_key(email):
    return f'email:code:cd:{email}'


def send_sms_code(phone):
    """发送短信验证码，写入 Redis，5 分钟有效。

    演示环境直接返回固定验证码 888888，便于前端联调。
    注意：不要把完整手机号写进日志。
    """
    code = DEMO_SMS_CODE
    _store_code(_sms_key(phone), code, SMS_CODE_TTL)
    # 生产环境在此调用短信网关；演示环境返回 code 供前端展示。
    return code


def verify_sms_code(phone, code):
    """校验验证码（一次性），成功返回 True，失败返回 False。"""
    if not code:
        return False
    cached = _load_code(_sms_key(phone))
    if not cached or str(cached) != str(code):
        return False
    # 校验成功后立即失效，防止重放。
    _drop_code(_sms_key(phone))
    return True


def send_email_code(email):
    """发送邮箱验证码：与短信共用 TTL / 一次性校验，标识换成邮箱。

    同一邮箱 60 秒内只允许发送一次；DEBUG 下不真正投递邮件，
    由接口把验证码回传给前端便于联调。
    """
    if not cache.add(_email_cooldown_key(email), '1', timeout=EMAIL_CODE_COOLDOWN):
        raise CodeRateLimited(EMAIL_CODE_COOLDOWN)

    code = f'{secrets.randbelow(10 ** 6):06d}'
    _store_code(_email_key(email), code, EMAIL_CODE_TTL)

    if not settings.DEBUG:
        # 生产环境走邮件网关；失败不阻断接口，交由前端提示重试。
        send_mail(
            '【星拍】注册验证码',
            f'你的注册验证码是 {code}，{EMAIL_CODE_TTL // 60} 分钟内有效。如非本人操作请忽略。',
            None,
            [email],
            fail_silently=True,
        )
    return code


def verify_email_code(email, code):
    """校验邮箱验证码（一次性），成功返回 True，失败返回 False。"""
    if not code:
        return False
    cached = _load_code(_email_key(email))
    if not cached or str(cached) != str(code):
        return False
    _drop_code(_email_key(email))
    return True


@transaction.atomic
def recalc_user_level(user):
    """按累计完成订单数重算用户等级，并在等级变化时写入快照。

    返回重算后的等级数字（1-9）。使用行锁避免并发升级产生重复快照。
    """
    locked = User.objects.select_for_update().get(pk=user.pk)
    target = get_level_by_orders(locked.completed_orders)['level']
    if locked.level == target:
        return target

    locked.level = target
    locked.save(update_fields=['level', 'updated_at'])
    UserLevelSnapshot.objects.create(user=locked, level=target)
    return target


# ---------------------------------------------------------------------------
# 报名资格（readiness）：资料齐全 + 日常照 >= 6 张 + 收货地址填写
# ---------------------------------------------------------------------------
MIN_TALENT_PHOTOS = 6


def profile_is_complete(profile) -> bool:
    """资料是否齐全：身高/体重/三围/用户类型必填，年龄必填或已勾选保密。"""
    if profile is None:
        return False
    body_ok = all(
        value is not None
        for value in (
            profile.height_cm, profile.weight_kg, profile.bust_cm,
            profile.waist_cm, profile.hip_cm,
        )
    )
    age_ok = profile.age is not None or profile.age_hidden
    return bool(body_ok and age_ok and profile.user_type)


def address_is_complete(address) -> bool:
    """收货地址是否可用：收货人、电话、详细地址非空。"""
    if address is None:
        return False
    return bool(
        (address.receiver_name or '').strip()
        and (address.phone or '').strip()
        and (address.detail or '').strip()
    )


def build_readiness(user) -> dict:
    """计算报名资格，返回 ``{'ready': bool, 'missing': [...]}``。

    missing 顺序固定为 profile -> photos -> address，便于前端按序引导。
    """
    missing = []
    if not profile_is_complete(getattr(user, 'profile', None)):
        missing.append('profile')

    photo_count = user.talent_photos.count() if user.pk else 0
    if photo_count < MIN_TALENT_PHOTOS:
        missing.append('photos')

    if not address_is_complete(getattr(user, 'shipping_address', None)):
        missing.append('address')

    return {'ready': not missing, 'missing': missing}


# 兼容别名：报名域按此命名接入（行为与返回值完全一致）
check_talent_readiness = build_readiness
