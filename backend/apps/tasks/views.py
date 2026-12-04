"""任务域 API。

统一响应格式：{code, message, data}。
权限规则：商家只能操作自己发布的任务 / 报名 / 订单；达人只能操作自己的报名 / 订单。
"""
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import (
    AuthenticationFailed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    ValidationError,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from common.exceptions import BizError
from common.responses import error, success

from . import services
from .audit import (
    log_application_reviewed,
    log_order_shipped,
    log_task_published,
    log_task_reviewed,
    schedule_audit,
)
from .constants import (
    APPLY_STATUS,
    LEVEL_DAILY_APPLY_LIMIT,
    TASK_CATEGORY,
    TASK_STATUS,
)
from .models import Order, ProductImage, Task, TaskApplication, UploadAsset
from .readiness import check_talent_readiness
from .serializers import (
    ApplySerializer,
    EmptySerializer,
    MarkReturnedSerializer,
    OrderSerializer,
    ShipOrderSerializer,
    SubmitOrderSerializer,
    TaskApplicationSerializer,
    TaskCreateSerializer,
    TaskReviewSerializer,
    TaskSerializer,
)


# ---------------------------------------------------------------------------
# 基础视图：所有异常统一转成 {code,message,data}
# ---------------------------------------------------------------------------
def _detail_message(detail):
    if isinstance(detail, dict):
        return '; '.join('%s: %s' % (k, _detail_message(v)) for k, v in detail.items())
    if isinstance(detail, (list, tuple)):
        return '; '.join(_detail_message(item) for item in detail)
    return str(detail)


class UnifiedAPIView(APIView):
    """统一异常响应格式的 APIView 基类。"""

    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        if isinstance(exc, BizError):
            return error(code=exc.code, message=exc.message, status=exc.status)
        if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
            return error(code='AUTHENTICATION_REQUIRED', message='请先登录', status=401)
        if isinstance(exc, PermissionDenied):
            return error(
                code='PERMISSION_DENIED',
                message=_detail_message(exc.detail),
                status=403,
            )
        if isinstance(exc, (NotFound, Http404)):
            return error(code='NOT_FOUND', message='资源不存在', status=404)
        if isinstance(exc, ValidationError):
            return error(
                code='VALIDATION_ERROR',
                message=_detail_message(exc.detail),
                status=exc.status_code or 400,
                data=exc.detail,
            )
        return super().handle_exception(exc)


# ---------------------------------------------------------------------------
# 角色 / 权限小工具
# ---------------------------------------------------------------------------
MERCHANT_ROLES = {'merchant', '商家', 'seller', '2'}
TALENT_ROLES = {'talent', '达人', 'buyer', '1'}


def _role(user):
    role = getattr(user, 'role', None)
    if role is None:
        role = getattr(user, 'user_type', None)
    if role is None:
        return ''
    return str(role).strip().lower()


def _is_merchant(user):
    return _role(user) in MERCHANT_ROLES or bool(getattr(user, 'is_staff', False))


def _is_talent(user):
    return _role(user) in TALENT_ROLES


def _require_merchant(user):
    if _is_talent(user) and not _is_merchant(user):
        raise PermissionDenied('仅商家可执行此操作')


def _require_talent(user):
    if _is_merchant(user) and not _is_talent(user):
        raise PermissionDenied('仅达人可执行此操作')


ADMIN_ROLE = 'admin'


def _is_platform_admin(user):
    """管理员判定与 ops 域 ``IsAdminRole`` 保持同一口径。

    单一事实来源在 ops，这里延迟导入复用；ops 不可用时按同一规则本地兜底，
    避免出现「能审核任务但看不了审计留痕」的口径分裂。
    """
    try:
        from apps.ops.permissions import IsAdminRole
    except Exception:  # noqa: BLE001 - ops 未就绪时本地兜底
        IsAdminRole = None

    if IsAdminRole is not None:
        return IsAdminRole.is_admin(user)

    return bool(
        getattr(user, 'is_authenticated', False)
        and (
            getattr(user, 'is_staff', False)
            or getattr(user, 'is_superuser', False)
            or getattr(user, 'role', None) == ADMIN_ROLE
        )
    )


def _require_platform_admin(user):
    """平台审核（任务审核）仅管理员可执行。"""
    if _is_platform_admin(user):
        return
    raise PermissionDenied('仅平台管理员可执行此操作')


def _user_level(user):
    """兼容 level 为整数、字符串或等级配置对象三种形态。"""
    level = getattr(user, 'level', 1)
    if level is None:
        return 1
    if hasattr(level, 'level'):
        level = level.level
    try:
        return int(level)
    except (TypeError, ValueError):
        return 1


def _check_daily_apply_limit(user):
    limit = LEVEL_DAILY_APPLY_LIMIT.get(_user_level(user))
    if limit is None:
        return
    today_count = TaskApplication.objects.filter(
        user=user, applied_at__date=timezone.localdate(),
    ).count()
    if today_count >= limit:
        raise BizError(
            '当前等级每日最多报名 %d 次，今日已报名 %d 次' % (limit, today_count)
        )


def _get_order_for_user(pk, user, merchant_side=False):
    """取订单并做归属校验；商家视角要求 user 是任务发布者。"""
    order = get_object_or_404(Order.objects.select_related('task', 'talent'), pk=pk)
    if merchant_side:
        if order.task.user_id != user.pk:
            raise PermissionDenied('只能操作自己发布任务的订单')
    elif order.talent_id != user.pk:
        raise PermissionDenied('只能操作自己的订单')
    return order


# ---------------------------------------------------------------------------
# 字典
# ---------------------------------------------------------------------------
class TaskCategoryListView(APIView):
    """GET /categories  任务类目字典（公开，供前端筛选与发布表单渲染）。"""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        data = [
            {'value': value, 'label': label}
            for value, label in TASK_CATEGORY.choices
        ]
        return success(data=data, message='获取任务类目成功')


# ---------------------------------------------------------------------------
# 任务
# ---------------------------------------------------------------------------
class TaskListCreateView(UnifiedAPIView):
    """GET /tasks  任务大厅
    POST /tasks  商家发布任务（pending_review）
    """

    def get(self, request):
        qs = Task.objects.select_related('user').prefetch_related('product_images').all()

        # 一次性注解「我是否已报名」，供 TaskSerializer.applied 使用（避免逐条 exists）
        user = request.user
        if user is not None and getattr(user, 'is_authenticated', False):
            qs = qs.annotate(
                _applied=Exists(
                    TaskApplication.objects.filter(task=OuterRef('pk'), user=user)
                )
            )

        category = request.query_params.get('category')
        if category:
            qs = qs.filter(category=category)

        task_type = request.query_params.get('type')
        if task_type:
            qs = qs.filter(type=task_type)

        status = request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)

        keyword = request.query_params.get('keyword') or request.query_params.get('q')
        if keyword:
            qs = qs.filter(Q(title__icontains=keyword) | Q(requirement__icontains=keyword))

        sort = request.query_params.get('sort') or request.query_params.get('ordering')
        if sort:
            order = request.query_params.get('order', '').lower()
            if sort.startswith('-'):
                qs = qs.order_by(sort)
            elif order in ('desc', 'descending', '-'):
                qs = qs.order_by('-' + sort)
            else:
                qs = qs.order_by(sort)
        else:
            qs = qs.order_by('-created_at')

        page = self.paginate_queryset(qs) if getattr(self, 'paginator', None) else None
        if page is not None:
            data = TaskSerializer(page, many=True, context={'request': request}).data
            return self.get_paginated_response(data)
        data = TaskSerializer(qs, many=True, context={'request': request}).data
        return success(data=data, message='获取任务列表成功')

    def post(self, request):
        _require_merchant(request.user)
        serializer = TaskCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = serializer.save(
            user=request.user,
            status=TASK_STATUS.PENDING_REVIEW,
        )
        schedule_audit(log_task_published, task=task, actor=request.user, request=request)
        return success(data=TaskSerializer(task).data, message='任务发布成功，等待平台审核')


class TaskDetailView(UnifiedAPIView):
    """GET /tasks/{id}"""

    def get(self, request, pk):
        qs = Task.objects.select_related('user').prefetch_related('product_images')
        user = request.user
        if user is not None and getattr(user, 'is_authenticated', False):
            qs = qs.annotate(
                _applied=Exists(
                    TaskApplication.objects.filter(task=OuterRef('pk'), user=user)
                )
            )
        task = get_object_or_404(qs, pk=pk)
        return success(
            data=TaskSerializer(task, context={'request': request}).data,
            message='获取任务详情成功',
        )


class TaskReviewView(UnifiedAPIView):
    """POST /tasks/{id}/review  平台审核任务（仅管理员）。

    通过 → recruiting 并记录审核时间；驳回 → closed 并记录驳回原因，
    商家需重新发布。任务审核端点归属 tasks 域（ops 只负责公告与审计读查询），
    与报名审核一样在此处写审计日志，保证口径一致。
    """

    def post(self, request, pk):
        _require_platform_admin(request.user)
        task = get_object_or_404(Task, pk=pk)
        if task.status != TASK_STATUS.PENDING_REVIEW:
            raise BizError(
                '仅「%s」的任务可以审核'
                % dict(TASK_STATUS.choices).get(TASK_STATUS.PENDING_REVIEW, '待审核'),
                code='TASK_STATUS_INVALID',
            )

        serializer = TaskReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        approved = serializer.validated_data['approved']
        note = serializer.validated_data.get('note') or ''

        if approved and task.deadline and task.deadline <= timezone.now():
            raise BizError('报名截止时间已过，无法通过审核，请先延长截止时间')

        task.reviewed_at = timezone.now()
        task.review_note = note
        task.status = TASK_STATUS.RECRUITING if approved else TASK_STATUS.CLOSED
        task.save(update_fields=['status', 'reviewed_at', 'review_note', 'updated_at'])

        schedule_audit(
            log_task_reviewed,
            task=task, approved=approved, actor=request.user, request=request, note=note,
        )
        return success(
            data=TaskSerializer(task).data,
            message='任务审核通过，已进入招募中' if approved else '已驳回该任务',
        )


class ApplyTaskView(UnifiedAPIView):
    """POST /tasks/{id}/apply  达人报名。

    校验顺序：角色 → 任务状态 → 报名截止 → 非本商家任务 → 未重复报名
        → 报名人数上限 → 招募名额 → 每日报名上限 → 达人资料完整度。

    资料校验放最后的两个考虑：
    1. 名额已满 / 今日已报满属于用户自己无法解除的阻塞，先返回可避免用户白补资料；
    2. 资料不全是可自愈的前置条件，只在其余条件全部通过时才查 readiness，
       抢名额场景下可以少一次无关查询。
    """

    def post(self, request, pk):
        _require_talent(request.user)
        task = get_object_or_404(Task, pk=pk)

        if task.status != TASK_STATUS.RECRUITING:
            raise BizError('任务当前不可报名')
        if task.deadline and task.deadline <= timezone.now():
            raise BizError('报名已截止')
        if task.user_id == request.user.pk:
            raise PermissionDenied('不能报名自己发布的任务')
        if TaskApplication.objects.filter(task=task, user=request.user).exists():
            raise BizError('您已报名该任务，请勿重复报名')

        if task.max_applicants and task.applications.count() >= task.max_applicants:
            raise BizError('报名人数已达上限')
        if task.orders.count() >= task.quantity:
            raise BizError('招募名额已满')

        _check_daily_apply_limit(request.user)

        # 资料完整度：判定口径在 accounts 域，这里只消费结果（缺失依赖时保守拒绝）。
        ready, missing = check_talent_readiness(request.user)
        if not ready:
            return error(
                code='PROFILE_INCOMPLETE',
                message='请先完善达人资料后再报名',
                status=400,
                data={'missing': missing},
            )

        serializer = ApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = TaskApplication.objects.create(
            task=task,
            user=request.user,
            note=serializer.validated_data.get('note', ''),
        )
        return success(
            data=TaskApplicationSerializer(application).data,
            message='报名成功，等待商家审核',
        )


# ---------------------------------------------------------------------------
# 报名
# ---------------------------------------------------------------------------
class ApplicationListView(UnifiedAPIView):
    """GET /applications  商家查看报名；?view=talent 时查看自己的报名。"""

    def get(self, request):
        view = request.query_params.get('view') or request.query_params.get('role') or 'merchant'
        if view == 'talent':
            qs = TaskApplication.objects.filter(user=request.user)
        else:
            qs = TaskApplication.objects.filter(task__user=request.user)

        status = request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)
        task_id = request.query_params.get('task')
        if task_id:
            qs = qs.filter(task_id=task_id)

        qs = qs.select_related('task', 'user').prefetch_related(
            'task__product_images'
        ).order_by('-applied_at')
        data = TaskApplicationSerializer(qs, many=True, context={'request': request}).data
        return success(data=data, message='获取报名列表成功')


class AcceptApplicationView(UnifiedAPIView):
    """POST /applications/{id}/accept  商家通过报名并派单（生成订单，进入 selected）"""

    def post(self, request, pk):
        _require_merchant(request.user)
        application = get_object_or_404(
            TaskApplication.objects.select_related('task'), pk=pk,
        )
        if application.task.user_id != request.user.pk:
            raise PermissionDenied('只能审核自己发布任务的报名')
        if application.status != APPLY_STATUS.PENDING:
            raise BizError('该报名已处理，不能重复审核')

        task = application.task
        if task.status != TASK_STATUS.RECRUITING:
            raise BizError(
                '任务当前不在招募中（%s），无法派单'
                % dict(TASK_STATUS.choices).get(task.status, task.status),
                code='TASK_NOT_RECRUITING',
            )
        if task.orders.count() >= task.quantity:
            raise BizError('招募名额已满，无法继续派单')

        with transaction.atomic():
            application.status = APPLY_STATUS.ACCEPTED
            application.decided_at = timezone.now()
            application.save(update_fields=['status', 'decided_at'])

            order = services.create_order_from_application(
                application, operator=request.user, note='商家通过报名并派单',
            )

            if task.orders.count() >= task.quantity:
                task.status = TASK_STATUS.CLOSED
                task.save(update_fields=['status'])

        schedule_audit(
            log_application_reviewed,
            application=application, accepted=True, actor=request.user, request=request,
        )
        return success(data=OrderSerializer(order).data, message='报名通过，订单已生成')


class RejectApplicationView(UnifiedAPIView):
    """POST /applications/{id}/reject  商家拒绝报名"""

    def post(self, request, pk):
        _require_merchant(request.user)
        application = get_object_or_404(
            TaskApplication.objects.select_related('task'), pk=pk,
        )
        if application.task.user_id != request.user.pk:
            raise PermissionDenied('只能审核自己发布任务的报名')
        if application.status != APPLY_STATUS.PENDING:
            raise BizError('该报名已处理，不能重复审核')

        application.status = APPLY_STATUS.REJECTED
        application.decided_at = timezone.now()
        application.save(update_fields=['status', 'decided_at'])
        schedule_audit(
            log_application_reviewed,
            application=application, accepted=False, actor=request.user, request=request,
        )
        return success(
            data=TaskApplicationSerializer(application).data,
            message='已拒绝该报名',
        )


# ---------------------------------------------------------------------------
# 订单
# ---------------------------------------------------------------------------
class OrderListView(UnifiedAPIView):
    """GET /orders  我的任务，按 status 筛选并区分商家 / 达人视角。"""

    def get(self, request):
        view = request.query_params.get('role') or request.query_params.get('view')
        if view in ('merchant', '商家'):
            qs = Order.objects.filter(task__user=request.user)
        elif view in ('talent', '达人'):
            qs = Order.objects.filter(talent=request.user)
        else:
            qs = Order.objects.filter(Q(talent=request.user) | Q(task__user=request.user))

        status = request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)
        task_id = request.query_params.get('task')
        if task_id:
            qs = qs.filter(task_id=task_id)

        qs = qs.select_related('task', 'talent').prefetch_related(
            'timeline', 'task__product_images'
        ).order_by('-created_at')
        data = OrderSerializer(qs, many=True, context={'request': request}).data
        return success(data=data, message='获取订单列表成功')


class OrderDetailView(UnifiedAPIView):
    """GET /orders/{id}"""

    def get(self, request, pk):
        order = get_object_or_404(
            Order.objects.select_related('task', 'talent').prefetch_related('timeline'), pk=pk,
        )
        if order.talent_id != request.user.pk and order.task.user_id != request.user.pk:
            raise PermissionDenied('无权查看该订单')
        return success(data=OrderSerializer(order).data, message='获取订单详情成功')


class ShipOrderView(UnifiedAPIView):
    """POST /orders/{id}/ship  商家发货：selected -> shipped（单号与快递公司必填）"""

    def post(self, request, pk):
        _require_merchant(request.user)
        order = _get_order_for_user(pk, request.user, merchant_side=True)
        if order.ship_no:
            raise BizError('该订单已填写发货单号，请勿重复提交', code='SHIP_INFO_EXISTS')
        serializer = ShipOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        order = services.ship_order(
            order,
            ship_no=data['ship_no'],
            ship_company=data['ship_company'],
            operator=request.user,
        )
        schedule_audit(log_order_shipped, order=order, actor=request.user, request=request)
        return success(data=OrderSerializer(order).data, message='已记录发货信息')


class StartShootingView(UnifiedAPIView):
    """POST /orders/{id}/start-shooting  达人开始拍摄：shipped -> shooting"""

    def post(self, request, pk):
        _require_talent(request.user)
        order = _get_order_for_user(pk, request.user)
        EmptySerializer(data=request.data).is_valid(raise_exception=True)
        order = services.start_shooting(order, operator=request.user)
        return success(data=OrderSerializer(order).data, message='订单已进入拍摄阶段')


class SubmitOrderView(UnifiedAPIView):
    """POST /orders/{id}/submit  达人提交成片：shooting -> submitted"""

    def post(self, request, pk):
        _require_talent(request.user)
        order = _get_order_for_user(pk, request.user)
        serializer = SubmitOrderSerializer(data=request.data, context={'order': order})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        order = services.advance_on_submit(
            order,
            images=data['images'],
            operator=request.user,
            note=data.get('note') or '达人提交成片',
        )
        return success(data=OrderSerializer(order).data, message='成片提交成功，等待审核')


class MarkReturnedView(UnifiedAPIView):
    """POST /orders/{id}/mark-returned  达人寄回：submitted -> returning"""

    def post(self, request, pk):
        _require_talent(request.user)
        order = _get_order_for_user(pk, request.user)
        serializer = MarkReturnedSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        order = services.mark_returned(
            order,
            return_no=data['return_no'],
            operator=request.user,
            note=data.get('note') or '达人已寄回商品',
        )
        return success(data=OrderSerializer(order).data, message='已记录寄回单号')


class CompleteOrderView(UnifiedAPIView):
    """POST /orders/{id}/complete  商家确认收货：returning -> completed，触发 order_completed 信号"""

    def post(self, request, pk):
        _require_merchant(request.user)
        order = _get_order_for_user(pk, request.user, merchant_side=True)
        EmptySerializer(data=request.data).is_valid(raise_exception=True)
        order = services.complete_order(order, operator=request.user)
        return success(data=OrderSerializer(order).data, message='订单已完成')


class ProductImageView(APIView):
    """GET /images/{id}  读取商品图片（无损 WebP，公开访问 + 长缓存）。

    图片是公开素材，不需要登录；用 ETag 支持 304，避免重复传输。
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, pk):
        from django.http import HttpResponse, HttpResponseNotModified
        from django.utils.cache import patch_cache_control

        img = get_object_or_404(ProductImage, pk=pk)
        etag = f'"{img.sha256}"'
        if request.headers.get('If-None-Match') == etag:
            return HttpResponseNotModified()
        resp = HttpResponse(bytes(img.data), content_type=img.mime or 'image/webp')
        resp['ETag'] = etag
        resp['Content-Length'] = str(img.size_bytes or len(img.data))
        patch_cache_control(resp, public=True, max_age=31536000, immutable=True)
        return resp


# ---------------------------------------------------------------------------
# 通用上传素材（参考图 / 成片图片 / 视频）
# ---------------------------------------------------------------------------
import hashlib
import io


class UploadAssetView(APIView):
    """POST /uploads  上传参考图或成片（图片转无损 WebP；视频原样存储）。"""

    permission_classes = [IsAuthenticated]

    ALLOWED_VIDEO = {'video/mp4', 'video/quicktime', 'video/webm'}
    MAX_IMAGE = 8 * 1024 * 1024
    MAX_VIDEO = 20 * 1024 * 1024

    def post(self, request):
        upload = request.FILES.get('file')
        if upload is None:
            raise BizError('请选择文件', code='FILE_REQUIRED', status=400)
        kind = request.data.get('kind') or 'reference'
        if kind not in ('reference', 'submission'):
            raise BizError('用途参数不正确', code='INVALID_KIND', status=400)

        content_type = (upload.content_type or '').split(';')[0].strip().lower()
        is_video = content_type in self.ALLOWED_VIDEO
        if not is_video and not content_type.startswith('image/'):
            raise BizError('仅支持图片或 mp4/mov/webm 视频', code='UNSUPPORTED_TYPE', status=400)

        raw = upload.read()
        limit = self.MAX_VIDEO if is_video else self.MAX_IMAGE
        if not raw or len(raw) > limit:
            raise BizError(
                f'文件为空或超过大小限制（视频 20MB / 图片 8MB）',
                code='FILE_TOO_LARGE', status=400,
            )

        sha256 = hashlib.sha256(raw).hexdigest()
        existing = UploadAsset.objects.filter(user=request.user, sha256=sha256).first()
        if existing:
            return success(data=self._payload(existing), message='该文件已上传过，已复用')

        width = height = 0
        if is_video:
            mime = content_type
            stored = raw
        else:
            from PIL import Image
            try:
                img = Image.open(io.BytesIO(raw))
                img.load()
                if max(img.size) > 1200:
                    img.thumbnail((1200, 1200), Image.LANCZOS)
                img = img.convert('RGBA') if 'A' in img.getbands() else img.convert('RGB')
                buf = io.BytesIO()
                img.save(buf, format='WEBP', lossless=True)
                stored = buf.getvalue()
                width, height = img.size
                mime = 'image/webp'
            except Exception:
                raise BizError('图片无法解析，请更换文件', code='INVALID_IMAGE', status=400)

        asset = UploadAsset.objects.create(
            user=request.user, kind=kind, data=stored, mime=mime,
            asset_type='video' if is_video else 'image',
            width=width, height=height, size_bytes=len(stored), sha256=sha256,
        )
        return success(data=self._payload(asset), message='上传成功')

    @staticmethod
    def _payload(asset):
        return {
            'id': asset.id,
            'url': f'/api/v1/tasks/uploads/{asset.id}',
            'type': asset.asset_type,
            'mime': asset.mime,
            'width': asset.width,
            'height': asset.height,
            'size_bytes': asset.size_bytes,
        }


class UploadAssetReadView(APIView):
    """GET /uploads/{id}  公开读取素材（图片/视频均支持，ETag + 长缓存）。"""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, pk):
        from django.http import HttpResponse, HttpResponseNotModified
        from django.utils.cache import patch_cache_control

        asset = get_object_or_404(UploadAsset, pk=pk)
        etag = f'"{asset.sha256}"'
        if request.headers.get('If-None-Match') == etag:
            return HttpResponseNotModified()
        resp = HttpResponse(bytes(asset.data), content_type=asset.mime)
        resp['ETag'] = etag
        resp['Accept-Ranges'] = 'bytes'
        patch_cache_control(resp, max_age=31536000, public=True, immutable=True)
        return resp
