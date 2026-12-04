"""用户域 API：注册 / 登录 / 短信 / 刷新 / 我 / 资料 / 日常照 /
头像 / 收货地址 / 报名资格 / 支付宝实名 / 等级。

成功与业务失败均返回统一响应结构 {code, message, data}；
DRF 校验/鉴权异常由 config 注册的 common.exceptions.custom_exception_handler
统一转换，无需在各视图内重复处理。
"""

import hashlib
import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpResponse, HttpResponseNotModified
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.cache import patch_cache_control
from rest_framework import serializers as drf_serializers
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.settings import api_settings as jwt_settings
from rest_framework_simplejwt.tokens import RefreshToken

from common.responses import error, success

from .imaging import to_square_webp, to_webp
from .models import (
    AlipayAccount,
    ShippingAddress,
    TalentPhoto,
    User,
    UserProfile,
)
from .serializers import (
    AlipaySerializer,
    LevelSerializer,
    LoginSerializer,
    MeSerializer,
    PHONE_RE,
    ReadinessSerializer,
    RegisterSerializer,
    ShippingAddressSerializer,
    TalentPhotoSerializer,
    UserProfileReadSerializer,
    UserProfileUpdateSerializer,
)
from .services import (
    EMAIL_CODE_TTL,
    MIN_TALENT_PHOTOS,
    SMS_CODE_TTL,
    CodeRateLimited,
    build_readiness,
    send_email_code,
    send_sms_code,
)

UserModel = get_user_model()

# 单个用户日常照数量上限
MAX_TALENT_PHOTOS = 20

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$')

try:
    # 若 simplejwt 的 token_blacklist 已安装，则启用服务端黑名单校验。
    from rest_framework_simplejwt.token_blacklist.models import (  # noqa: F401
        BlacklistedToken,
        OutstandingToken,
    )
    BLACKLIST_ENABLED = True
except ImportError:  # pragma: no cover - 取决于 config 是否安装 blacklist app
    BLACKLIST_ENABLED = False


def _issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
    }


class SendSmsCodeView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        phone = request.data.get('phone', '')
        if not isinstance(phone, str) or not re.fullmatch(PHONE_RE, phone):
            raise drf_serializers.ValidationError({'phone': '手机号格式不正确'})
        code = send_sms_code(phone)
        data = {'expires_in': SMS_CODE_TTL}
        # 演示环境返回固定验证码便于联调；生产环境禁止回传。
        if settings.DEBUG:
            data['code'] = code
        return success(data)


class SendEmailCodeView(APIView):
    """POST /auth/email/send  发送邮箱验证码（注册用）。

    与短信接口同构：DEBUG 下回传验证码便于联调，生产环境仅发邮件。
    """

    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email', '')
        if not isinstance(email, str) or not EMAIL_RE.match(email.strip()):
            raise drf_serializers.ValidationError({'email': '邮箱格式不正确'})
        email = email.strip().lower()
        if UserModel.objects.filter(email__iexact=email).exists():
            raise drf_serializers.ValidationError({'email': '该邮箱已注册'})
        try:
            code = send_email_code(email)
        except CodeRateLimited as exc:
            return error(
                'CODE_RATE_LIMITED',
                f'验证码发送过于频繁，请 {exc.retry_after} 秒后重试',
                status=429,
            )
        data = {'expires_in': EMAIL_CODE_TTL}
        if settings.DEBUG:
            data['code'] = code
        return success(data)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        data = _issue_tokens(user)
        data['user'] = MeSerializer(user).data
        return success(data)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        data = _issue_tokens(user)
        data['user'] = MeSerializer(user).data
        return success(data)


class RefreshView(APIView):
    """刷新 access token；校验 refresh token 是否已在服务端黑名单中。"""

    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.data.get('refresh', '')
        if not refresh_token:
            raise drf_serializers.ValidationError({'refresh': 'refresh 不能为空'})

        try:
            token = RefreshToken(refresh_token)
        except Exception:
            return error('INVALID_TOKEN', 'refresh 无效或已过期', status=401)

        if BLACKLIST_ENABLED:
            jti = token.payload.get('jti')
            if jti and BlacklistedToken.objects.filter(token__jti=jti).exists():
                return error('TOKEN_BLACKLISTED', 'refresh 已失效，请重新登录', status=401)

        try:
            token.verify()
        except Exception:
            return error('INVALID_TOKEN', 'refresh 无效或已过期', status=401)

        user_id = token.payload.get(jwt_settings.USER_ID_FIELD)
        if not user_id:
            return error('INVALID_TOKEN', 'refresh 无效', status=401)
        try:
            user = UserModel.objects.get(pk=user_id)
        except UserModel.DoesNotExist:
            return error('ACCOUNT_NOT_FOUND', '账号不存在', status=401)
        if user.status == User.Status.BANNED or not user.is_active:
            return error('ACCOUNT_UNAVAILABLE', '账号不可用，请重新登录', status=401)

        data = {'access': str(token.access_token)}
        if BLACKLIST_ENABLED:
            # 轮换：旧 refresh 入黑名单，下发新的 refresh。
            token.blacklist()
            data['refresh'] = str(RefreshToken.for_user(user))
        return success(data)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success(MeSerializer(request.user).data)


class AlipayView(APIView):
    """GET/PUT /me/alipay  支付宝实名信息（提现前置）。

    GET 返回三态：unbound 未提交 / pending 待审核 / verified 已认证 / rejected 已驳回，
    让前端刷新后仍能区分「没交过」和「交了在审核」，避免重复提交。
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        instance = AlipayAccount.objects.filter(user=request.user).first()
        if instance is None:
            return success({
                'real_name': '',
                'alipay_account': '',
                'phone': '',
                'status': 'unbound',
                'verified_at': None,
            })
        return success({
            'real_name': instance.real_name or '',
            'alipay_account': instance.alipay_account or '',
            'phone': getattr(instance, 'phone', '') or '',
            'status': instance.status,
            'verified_at': instance.verified_at,
        })

    def put(self, request):
        user = request.user
        instance, _created = AlipayAccount.objects.get_or_create(user=user)
        if instance.status == AlipayAccount.Status.VERIFIED:
            return error('ALIPAY_ALREADY_VERIFIED', '已实名认证，不能修改实名信息', status=409)

        serializer = AlipaySerializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save(
            status=AlipayAccount.Status.PENDING,
            verified_at=None,
        )
        _audit(
            request, 'update', request.user.pk, '提交支付宝实名信息',
            {
                'real_name': instance.real_name,
                'alipay_account_tail': (instance.alipay_account or '')[-4:],
                'phone_tail': (instance.phone or '')[-4:],
            },
        )
        return success(AlipaySerializer(instance).data)


class LevelsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        payload = LevelSerializer.build_progress(request.user)
        return success(LevelSerializer(payload).data)


# ---------------------------------------------------------------------------
# 资料 / 日常照 / 头像 / 收货地址 / 报名资格
# ---------------------------------------------------------------------------

def _audit(request, action, target_id, summary, changes=None):
    """写审计日志；ops 未就绪或异常时静默跳过，绝不影响主流程。"""
    try:
        from apps.ops.services import log_change
        log_change(request, action, 'user', target_id, summary, changes or {})
    except Exception:  # pragma: no cover - 审计失败不影响业务
        pass


def _get_profile(user):
    """取（必要时创建）用户资料，注册链路缺失时兜底。"""
    profile, _created = UserProfile.objects.get_or_create(
        user=user, defaults={'nickname': user.phone[-4:]},
    )
    return profile


def _read_upload(request, field='file'):
    """从 multipart 中取上传文件并校验存在性/大小。"""
    upload = request.FILES.get(field)
    if upload is None:
        raise ValidationError({field: '请上传图片文件'})
    raw = upload.read()
    if not raw:
        raise ValidationError({field: '文件内容为空'})
    return raw


def _profile_payload(user):
    """资料 + 完成度：completed 只反映资料本身，missing 为整体缺口。"""
    profile = _get_profile(user)
    data = dict(UserProfileReadSerializer(profile).data)
    readiness = build_readiness(user)
    data['completed'] = 'profile' not in readiness['missing']
    data['missing'] = readiness['missing']
    return data


class MyProfileView(APIView):
    """GET/PUT /me/profile  模卡资料读取与更新。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success(_profile_payload(request.user))

    def put(self, request):
        profile = _get_profile(request.user)
        serializer = UserProfileUpdateSerializer(
            profile, data=request.data, partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        _audit(
            request, 'update', request.user.pk, '更新达人资料',
            {k: request.data.get(k) for k in (
                'height_cm', 'weight_kg', 'age', 'age_hidden',
                'bust_cm', 'waist_cm', 'hip_cm', 'user_type',
            ) if k in request.data},
        )
        return success(_profile_payload(request.user))


class MyPhotosView(APIView):
    """GET/POST /me/photos  我的日常照列表与上传。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = TalentPhoto.objects.filter(user=request.user).order_by('sort', 'id')
        return success({
            'count': qs.count(),
            'min_required': MIN_TALENT_PHOTOS,
            'max_allowed': MAX_TALENT_PHOTOS,
            'items': TalentPhotoSerializer(qs, many=True).data,
        })

    def post(self, request):
        user = request.user
        raw = _read_upload(request)

        count = TalentPhoto.objects.filter(user=user).count()
        if count >= MAX_TALENT_PHOTOS:
            return error(
                'PHOTO_LIMIT_REACHED',
                f'日常照最多 {MAX_TALENT_PHOTOS} 张',
                status=409,
            )

        try:
            data, width, height = to_webp(raw)
        except ValueError as exc:
            raise ValidationError({'file': str(exc)})

        digest = hashlib.sha256(data).hexdigest()
        existing = TalentPhoto.objects.filter(user=user, sha256=digest).first()
        if existing is not None:
            # 幂等：同一张图重复上传直接返回已有记录
            payload = dict(TalentPhotoSerializer(existing).data)
            payload['duplicated'] = True
            return success(payload)

        photo = TalentPhoto.objects.create(
            user=user,
            data=data,
            mime='image/webp',
            width=width,
            height=height,
            size_bytes=len(data),
            sha256=digest,
            sort=count,
        )
        payload = dict(TalentPhotoSerializer(photo).data)
        payload['duplicated'] = False
        return success(payload, status=201)


class MyPhotoDeleteView(APIView):
    """DELETE /me/photos/{id}  删除自己的日常照。"""

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        photo = TalentPhoto.objects.filter(pk=pk, user=request.user).first()
        if photo is None:
            return error('PHOTO_NOT_FOUND', '照片不存在', status=404)
        photo.delete()
        return success({'id': pk, 'deleted': True})


class TalentPhotoView(APIView):
    """GET /photos/{id}  公开读取日常照（WebP + ETag + 长缓存）。"""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, pk):
        photo = get_object_or_404(TalentPhoto, pk=pk)
        etag = f'"{photo.sha256}"'
        if request.headers.get('If-None-Match') == etag:
            return HttpResponseNotModified()
        resp = HttpResponse(
            bytes(photo.data), content_type=photo.mime or 'image/webp',
        )
        resp['ETag'] = etag
        resp['Content-Length'] = str(photo.size_bytes or len(photo.data))
        patch_cache_control(resp, public=True, max_age=31536000, immutable=True)
        return resp


class MyAvatarView(APIView):
    """PUT /me/avatar  上传头像：居中裁切为 400x400 WebP。"""

    permission_classes = [IsAuthenticated]

    def put(self, request):
        raw = _read_upload(request)
        try:
            data, _width, _height = to_square_webp(raw, size=400, quality=88)
        except ValueError as exc:
            raise ValidationError({'file': str(exc)})

        profile = _get_profile(request.user)
        profile.avatar_data = data
        profile.avatar_mime = 'image/webp'
        profile.avatar_sha256 = hashlib.sha256(data).hexdigest()
        profile.avatar_updated_at = timezone.now()
        profile.save(update_fields=[
            'avatar_data', 'avatar_mime', 'avatar_sha256',
            'avatar_updated_at', 'updated_at',
        ])
        return success({'url': profile.avatar_url})


class PublicUserView(APIView):
    """GET /users/{user_id}  公开的用户主页信息。

    用于社区 / 聊天中查看他人资料：昵称、头像、等级、加入时间、
    近期社区分享，以及最近 5 条报名记录。
    不返回手机号、支付宝、收货地址等敏感信息。
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        from apps.community.models import CommunityPost
        from apps.tasks.models import TaskApplication

        user = get_object_or_404(
            get_user_model().objects.select_related('profile'), pk=user_id,
        )
        profile = getattr(user, 'profile', None)

        # 等级名称：优先取 LEVELS 配置，缺失时用 User.level 数字
        level_name = ''
        try:
            from .constants import LEVELS
            for item in LEVELS:
                if int(item.get('level', 0)) == int(user.level or 1):
                    level_name = item.get('name', '')
                    break
        except (ImportError, AttributeError, TypeError, ValueError):
            level_name = ''

        nickname = (getattr(profile, 'nickname', '') or '').strip()
        if not nickname:
            nickname = getattr(user, 'nickname', '') or f'用户#{user.pk}'

        # 头像：有二进制头像时走公开头像端点
        avatar_url = ''
        if profile is not None and profile.avatar_data:
            avatar_url = f'/api/v1/accounts/avatars/{user.pk}'
        elif profile is not None and profile.avatar:
            avatar_url = profile.avatar

        # 近期社区分享（仅公开帖）
        posts = (
            CommunityPost.objects
            .filter(user=user, visibility='public')
            .order_by('-created_at')[:10]
        )
        post_items = [
            {
                'id': p.pk,
                'title': p.title,
                'content': p.content,
                'images': p.images or [],
                'category': p.category,
                'category_display': p.get_category_display(),
                'like_count': p.like_count,
                'comment_count': p.comment_count,
                'created_at': p.created_at,
            }
            for p in posts
        ]

        # 最近 5 条报名记录
        applications = (
            TaskApplication.objects
            .filter(user=user)
            .select_related('task')
            .order_by('-applied_at')[:5]
        )
        app_items = [
            {
                'id': a.pk,
                'status': a.status,
                'status_label': a.get_status_display(),
                'applied_at': a.applied_at,
                'task': {
                    'id': a.task_id,
                    'title': getattr(a.task, 'title', ''),
                    'category': getattr(a.task, 'category', ''),
                    'commission': str(getattr(a.task, 'commission', '') or ''),
                    'type': getattr(a.task, 'type', ''),
                },
            }
            for a in applications
        ]

        return success({
            'id': user.pk,
            'nickname': nickname,
            'avatar_url': avatar_url,
            'role': user.role,
            'level': user.level,
            'level_name': level_name,
            'completed_orders': user.completed_orders,
            'credit_score': user.credit_score,
            'city': getattr(profile, 'city', '') or '',
            'style': getattr(profile, 'style', '') or '',
            'follower_count': getattr(profile, 'follower_count', 0) or 0,
            'date_joined': user.date_joined,
            'post_count': CommunityPost.objects.filter(
                user=user, visibility='public'
            ).count(),
            'posts': post_items,
            'applications': app_items,
            'is_self': request.user.pk == user.pk,
        })


class AvatarView(APIView):
    """GET /avatars/{user_id}  公开读取头像。"""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, user_id):
        profile = UserProfile.objects.filter(user_id=user_id).first()
        if profile is None or not profile.avatar_data:
            return error('AVATAR_NOT_FOUND', '头像不存在', status=404)
        etag = f'"{profile.avatar_sha256}"' if profile.avatar_sha256 else None
        if etag and request.headers.get('If-None-Match') == etag:
            return HttpResponseNotModified()
        data = bytes(profile.avatar_data)
        resp = HttpResponse(data, content_type=profile.avatar_mime or 'image/webp')
        if etag:
            resp['ETag'] = etag
        resp['Content-Length'] = str(len(data))
        patch_cache_control(resp, public=True, max_age=31536000, immutable=True)
        return resp


class MyAddressView(APIView):
    """GET/PUT /me/address  收货地址读取与更新（支持部分字段）。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        address = ShippingAddress.objects.filter(user=request.user).first()
        if address is None:
            return success(ShippingAddressSerializer(ShippingAddress()).data)
        return success(ShippingAddressSerializer(address).data)

    def put(self, request):
        address, _created = ShippingAddress.objects.get_or_create(
            user=request.user,
        )
        serializer = ShippingAddressSerializer(
            address, data=request.data, partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success(ShippingAddressSerializer(address).data)


class ReadinessView(APIView):
    """GET /me/readiness  报名资格：{ready, missing}。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        payload = ReadinessSerializer.build(request.user)
        return success(ReadinessSerializer(payload).data)
