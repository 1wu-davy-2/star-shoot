from django.db import IntegrityError
from django.db.models import Exists, F, OuterRef, Prefetch, Value
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.exceptions import BizError
from common.responses import error, success

from .constants import CONTENT_STATUS, POST_CATEGORY, VISIBILITY
from .models import CommunityComment, CommunityLike, CommunityPost
from .serializers import (
    CommunityCommentCreateSerializer,
    CommunityCommentSerializer,
    CommunityPostCreateSerializer,
    CommunityPostSerializer,
)
from .services import create_post, toggle_like


def ok(data=None, message="success"):
    """统一成功响应 {code, message, data}。"""
    try:
        return success(data=data, message=message)
    except TypeError:  # 兼容 backend-core 响应函数签名差异
        return Response({"code": 0, "message": message, "data": data})


def fail(message="操作失败", code=400, data=None):
    """统一失败响应 {code, message, data}。"""
    try:
        return error(data=data, message=message, code=code)
    except TypeError:  # 兼容 backend-core 响应函数签名差异
        return Response({"code": code, "message": message, "data": data})


def _validation_message(errors):
    """从 DRF 校验错误中提取可读文案。"""
    if isinstance(errors, dict):
        for key in ("detail", "non_field_errors"):
            if key in errors:
                return _validation_message(errors[key])
        for value in errors.values():
            return _validation_message(value)
    if isinstance(errors, (list, tuple)) and errors:
        return str(errors[0])
    return str(errors) if errors else "参数错误"


def _visible_post_or_none(pk, user=None):
    post = CommunityPost.objects.filter(pk=pk).select_related("user").first()
    if post is None:
        return None
    is_public = (
        post.visibility == VISIBILITY.PUBLIC
        and post.content_status == CONTENT_STATUS.APPROVED
    )
    if not is_public and getattr(user, "pk", None) != post.user_id:
        return None
    return post


def _annotate_liked(queryset, user):
    if getattr(user, "is_authenticated", False):
        subquery = CommunityLike.objects.filter(post_id=OuterRef("pk"), user=user)
        return queryset.annotate(liked_by_me=Exists(subquery))
    return queryset


def _paginate(request, queryset, context):
    try:
        page = max(int(request.query_params.get("page", 1)), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = int(request.query_params.get("page_size", 20))
    except (TypeError, ValueError):
        page_size = 20
    page_size = min(max(page_size, 1), 50)

    total = queryset.count()
    items = queryset[(page - 1) * page_size : page * page_size]
    return {
        "items": CommunityPostSerializer(items, many=True, context=context).data,
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
    }


class PostListCreateView(APIView):
    """GET /posts 信息流；POST /posts 手动发帖。"""

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated()]
        return [AllowAny()]

    def get(self, request):
        queryset = CommunityPost.objects.filter(
            visibility=VISIBILITY.PUBLIC,
            content_status=CONTENT_STATUS.APPROVED,
        ).select_related("user")

        category = request.query_params.get("category")
        if category in POST_CATEGORY.values:
            queryset = queryset.filter(category=category)

        ordering = request.query_params.get("ordering", "latest")
        if ordering == "hot":
            queryset = queryset.order_by("-like_count", "-created_at")
        else:
            queryset = queryset.order_by("-created_at")

        queryset = _annotate_liked(queryset, request.user)
        return ok(_paginate(request, queryset, {"request": request}))

    def post(self, request):
        serializer = CommunityPostCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return fail(_validation_message(serializer.errors), 400)
        try:
            post = create_post(request.user, serializer.validated_data)
        except BizError as exc:
            return fail(getattr(exc, "message", str(exc)), 400)
        except IntegrityError:
            return fail("关联的订单不存在", 400)
        post = CommunityPost.objects.select_related("user").get(pk=post.pk)
        return ok(CommunityPostSerializer(post, context={"request": request}).data)


class PostDetailView(APIView):
    """GET /posts/{id}。"""

    permission_classes = [AllowAny]

    def get(self, request, pk):
        post = _visible_post_or_none(pk, request.user)
        if post is None:
            return fail("帖子不存在或不可见", 404)
        post = _annotate_liked(
            CommunityPost.objects.filter(pk=post.pk).select_related("user"), request.user
        ).first()
        return ok(CommunityPostSerializer(post, context={"request": request}).data)


class PostLikeView(APIView):
    """POST /posts/{id}/like 点赞 / 取消点赞。"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        post = CommunityPost.objects.filter(pk=pk).first()
        if post is None:
            return fail("帖子不存在", 404)
        liked, like_count = toggle_like(post, request.user)
        return ok({"liked": liked, "like_count": like_count})


class PostCommentListCreateView(APIView):
    """GET/POST /posts/{id}/comments，支持 parent_id 楼中楼。"""

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated()]
        return [AllowAny()]

    @staticmethod
    def _get_visible_post(pk, user):
        return _visible_post_or_none(pk, user)

    def get(self, request, pk):
        post = self._get_visible_post(pk, request.user)
        if post is None:
            return fail("帖子不存在或不可见", 404)

        replies_prefetch = Prefetch(
            "replies",
            queryset=CommunityComment.objects.select_related("user").order_by("created_at"),
            to_attr="prefetched_replies",
        )
        comments = (
            CommunityComment.objects.filter(post=post, parent__isnull=True)
            .select_related("user")
            .prefetch_related(replies_prefetch)
            .order_by("created_at")
        )
        data = CommunityCommentSerializer(comments, many=True, context={"request": request}).data
        return ok({"items": data, "total": len(data)})

    def post(self, request, pk):
        post = self._get_visible_post(pk, request.user)
        if post is None:
            return fail("帖子不存在或不可见", 404)

        serializer = CommunityCommentCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return fail(_validation_message(serializer.errors), 400)
        parent_id = serializer.validated_data.get("parent_id")
        if parent_id is not None:
            parent = CommunityComment.objects.filter(pk=parent_id, post=post).first()
            if parent is None:
                return fail("父评论不存在或不属于该帖子", 400)
            # 统一收敛为两层：回复楼中楼时挂到顶层评论下
            if parent.parent_id is not None:
                parent_id = parent.parent_id

        comment = CommunityComment.objects.create(
            post=post,
            user=request.user,
            content=serializer.validated_data["content"],
            parent_id=parent_id,
        )
        CommunityPost.objects.filter(pk=post.pk).update(
            comment_count=F("comment_count") + Value(1)
        )
        comment = CommunityComment.objects.select_related("user").get(pk=comment.pk)
        return ok(CommunityCommentSerializer(comment, context={"request": request}).data)


class MyPostListView(APIView):
    """GET /my/posts 我的帖子（含私密、待审核）。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = (
            CommunityPost.objects.filter(user=request.user)
            .select_related("user")
            .order_by("-created_at")
        )
        queryset = _annotate_liked(queryset, request.user)
        return ok(_paginate(request, queryset, {"request": request}))
