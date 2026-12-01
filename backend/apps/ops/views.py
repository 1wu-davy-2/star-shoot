"""运营域视图：公告（前台只读 + 后台管理）与审计日志查询。"""
from __future__ import annotations

from datetime import datetime, time

from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from common.responses import error, success

from .constants import AUDIT_ACTION, NOTICE_LEVEL
from .models import AuditLog, Notice
from .permissions import IsAdminRole
from .serializers import AuditLogSerializer, NoticeSerializer, NoticeWriteSerializer
from .services import NOTICE_TRACKED_FIELDS, build_changes, log_change, snapshot


def ok(data=None, message="success"):
    """统一成功响应 {code, message, data}。"""
    try:
        return success(data=data, message=message)
    except TypeError:  # 兼容 common.responses 签名差异
        return Response({"code": 0, "message": message, "data": data})


def fail(message="操作失败", code=400, data=None):
    """统一失败响应 {code, message, data}。"""
    try:
        return error(data=data, message=message, code=code)
    except TypeError:  # 兼容 common.responses 签名差异
        return Response({"code": code, "message": message, "data": data})


def _validation_message(errors) -> str:
    """从 DRF 校验错误中提取可读文案。"""
    if isinstance(errors, dict):
        for key in ("detail", "non_field_errors"):
            if key in errors:
                return _validation_message(errors[key])
        for value in errors.values():
            return _validation_message(value)
    if isinstance(errors, (list, tuple)) and errors:
        return _validation_message(errors[0])
    return str(errors) if errors else "参数错误"


def _int_param(request, name: str, default: int) -> int:
    try:
        return int(request.query_params.get(name, default))
    except (TypeError, ValueError):
        return default


def _pagination(request, default_size: int = 20, max_size: int = 100) -> tuple[int, int]:
    page = max(_int_param(request, "page", 1), 1)
    page_size = _int_param(request, "page_size", default_size)
    return page, min(max(page_size, 1), max_size)


def _paginate(queryset, page: int, page_size: int, serialize) -> dict:
    total = queryset.count()
    items = queryset[(page - 1) * page_size : page * page_size]
    return {
        "items": serialize(items),
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
    }


def _is_admin(user) -> bool:
    return IsAdminRole.is_admin(user)


class NoticeListCreateView(APIView):
    """GET /notices 公告列表（公开）；POST /notices 发布公告（管理员）。"""

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminRole()]
        return [AllowAny()]

    def get(self, request):
        # 管理员可见全部（含已下架），便于后台管理；公开访客只能看到生效公告
        queryset = Notice.objects.select_related("created_by")
        if not _is_admin(request.user):
            queryset = queryset.filter(is_active=True)
        else:
            # all=1 显式要求「含停用」的全量列表，优先级高于 is_active 过滤；
            # 非管理员传 all=1 无效，仍然只返回生效公告。
            show_all = (request.query_params.get("all") or "").strip().lower() in {
                "1",
                "true",
                "yes",
            }
            status = request.query_params.get("is_active")
            if not show_all and status in {"0", "1"}:
                queryset = queryset.filter(is_active=status == "1")

        level = request.query_params.get("level")
        if level in NOTICE_LEVEL.values:
            queryset = queryset.filter(level=level)

        # 置顶优先，其次按发布时间倒序
        queryset = queryset.order_by("-is_pinned", "-published_at", "-id")
        page, page_size = _pagination(request)
        data = _paginate(
            queryset,
            page,
            page_size,
            lambda items: NoticeSerializer(items, many=True, context={"request": request}).data,
        )
        return ok(data)

    def post(self, request):
        serializer = NoticeWriteSerializer(data=request.data)
        if not serializer.is_valid():
            return fail(_validation_message(serializer.errors), 400)

        notice = Notice.objects.create(
            created_by=request.user if getattr(request.user, "pk", None) else None,
            **serializer.validated_data,
        )
        log_change(
            request,
            "create",
            "notice",
            notice.pk,
            f"发布公告：{notice.title}",
            {"after": snapshot(notice, NOTICE_TRACKED_FIELDS + ("content",))},
        )
        return ok(NoticeSerializer(notice, context={"request": request}).data, "发布成功")


class NoticeDetailView(APIView):
    """GET /notices/{id} 详情（公开）；PUT / DELETE 仅管理员。"""

    def get_permissions(self):
        if self.request.method in ("PUT", "PATCH", "DELETE"):
            return [IsAdminRole()]
        return [AllowAny()]

    @staticmethod
    def _get_notice(pk, user):
        notice = Notice.objects.select_related("created_by").filter(pk=pk).first()
        if notice is None:
            return None
        if not notice.is_active and not _is_admin(user):
            return None
        return notice

    def get(self, request, pk):
        notice = self._get_notice(pk, request.user)
        if notice is None:
            return fail("公告不存在或已下架", 404)
        return ok(NoticeSerializer(notice, context={"request": request}).data)

    def put(self, request, pk):
        notice = self._get_notice(pk, request.user)
        if notice is None:
            return fail("公告不存在", 404)

        before = snapshot(notice, NOTICE_TRACKED_FIELDS + ("content",))
        serializer = NoticeWriteSerializer(notice, data=request.data, partial=True)
        if not serializer.is_valid():
            return fail(_validation_message(serializer.errors), 400)
        serializer.save()

        after = snapshot(notice, NOTICE_TRACKED_FIELDS + ("content",))
        changes = build_changes(before, after)
        log_change(
            request,
            "update",
            "notice",
            notice.pk,
            f"修改公告：{notice.title}",
            changes,
        )
        return ok(NoticeSerializer(notice, context={"request": request}).data, "修改成功")

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        """软删除：置 is_active=False 保留历史，并写入审计。"""
        notice = self._get_notice(pk, request.user)
        if notice is None:
            return fail("公告不存在", 404)

        notice.is_active = False
        notice.save(update_fields=["is_active", "updated_at"])
        log_change(
            request,
            "delete",
            "notice",
            notice.pk,
            f"下架公告：{notice.title}",
            {"before": {"is_active": True}, "after": {"is_active": False}},
        )
        return ok({"id": notice.pk, "is_active": False}, "已下架")


class AuditLogListView(APIView):
    """GET /audit-logs 审计日志查询（仅管理员）。

    支持 target_type / action / actor / date_from / date_to / keyword 过滤。
    """

    permission_classes = [IsAdminRole]

    def get(self, request):
        queryset = AuditLog.objects.select_related("actor")

        target_type = (request.query_params.get("target_type") or "").strip()
        if target_type:
            queryset = queryset.filter(target_type=target_type)

        action = (request.query_params.get("action") or "").strip()
        if action in AUDIT_ACTION.values:
            queryset = queryset.filter(action=action)

        # actor 支持「用户 ID」或「昵称模糊」
        actor = (request.query_params.get("actor") or "").strip()
        if actor:
            if actor.isdigit():
                queryset = queryset.filter(actor_id=int(actor))
            else:
                queryset = queryset.filter(actor_name__icontains=actor)

        date_from = _parse_dt(request.query_params.get("date_from"), end_of_day=False)
        if date_from is not None:
            queryset = queryset.filter(created_at__gte=date_from)

        date_to = _parse_dt(request.query_params.get("date_to"), end_of_day=True)
        if date_to is not None:
            queryset = queryset.filter(created_at__lte=date_to)

        keyword = (request.query_params.get("keyword") or "").strip()
        if keyword:
            queryset = queryset.filter(summary__icontains=keyword)

        queryset = queryset.order_by("-created_at", "-id")
        page, page_size = _pagination(request)
        data = _paginate(
            queryset,
            page,
            page_size,
            lambda items: AuditLogSerializer(items, many=True, context={"request": request}).data,
        )
        return ok(data)


class AuditLogDetailView(APIView):
    """GET /audit-logs/{id} 单条审计详情（仅管理员）。"""

    permission_classes = [IsAdminRole]

    def get(self, request, pk):
        log = AuditLog.objects.select_related("actor").filter(pk=pk).first()
        if log is None:
            return fail("日志不存在", 404)
        return ok(AuditLogSerializer(log, context={"request": request}).data)


def _parse_dt(raw, *, end_of_day: bool = False):
    """解析 ``2026-01-01`` 或 ``2026-01-01 12:00:00``，统一返回 aware datetime。

    注意：Django 4.2 的 ``parse_datetime`` 在 Python 3.11 下会把纯日期
    ``2026-01-01`` 解析成当天 00:00:00，因此必须先按 ``parse_date`` 判定
    纯日期，才能让 ``end_of_day`` 生效。
    """
    if not raw:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        day = parse_date(text)
        if day is not None:
            value: datetime = datetime.combine(day, time.max if end_of_day else time.min)
        else:
            parsed = parse_datetime(text)
            if parsed is None:
                return None
            value = parsed
    except (TypeError, ValueError):
        # 形似日期但取值非法（如 2026-13-40）时忽略该过滤条件，不报 500
        return None
    if timezone.is_naive(value):
        value = timezone.make_aware(value, timezone.get_current_timezone())
    return value
