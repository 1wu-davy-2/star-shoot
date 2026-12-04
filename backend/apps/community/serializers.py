from rest_framework import serializers

from .constants import POST_CATEGORY, VISIBILITY
from .models import CommunityComment, CommunityLike, CommunityPost
from .services import check_content


def user_display_name(user):
    # 优先展示资料昵称，避免直接暴露手机号
    profile = getattr(user, "profile", None)
    nickname = getattr(profile, "nickname", None)
    if nickname:
        return str(nickname)
    for field in ("nickname", "username", "phone"):
        value = getattr(user, field, None)
        if value:
            text = str(value)
            if len(text) == 11 and text.isdigit():
                return f"{text[:3]}****{text[-4:]}"
            return text
    return f"用户#{getattr(user, 'pk', '')}"


class CommunityPostSerializer(serializers.ModelSerializer):
    """帖子输出（信息流 / 详情 / 我的帖子共用）。"""

    user_id = serializers.IntegerField(source="user.pk", read_only=True)
    user_name = serializers.SerializerMethodField()
    user_avatar = serializers.SerializerMethodField()
    user_level = serializers.SerializerMethodField()
    user_level_name = serializers.SerializerMethodField()
    category_display = serializers.CharField(source="get_category_display", read_only=True)
    order_id = serializers.IntegerField(read_only=True)
    is_liked = serializers.SerializerMethodField()

    class Meta:
        model = CommunityPost
        fields = (
            "id",
            "user_id",
            "user_name",
            "user_avatar",
            "user_level",
            "user_level_name",
            "order_id",
            "title",
            "content",
            "images",
            "category",
            "category_display",
            "visibility",
            "is_auto",
            "content_status",
            "like_count",
            "comment_count",
            "created_at",
            "is_liked",
        )
        read_only_fields = fields

    def get_user_name(self, obj):
        return user_display_name(obj.user)

    def get_user_avatar(self, obj):
        """作者头像地址；无头像返回空串，前端回退到昵称首字。"""
        profile = getattr(obj.user, "profile", None)
        if profile is None:
            return ""
        if profile.avatar_data:
            return f"/api/v1/accounts/avatars/{obj.user_id}"
        return profile.avatar or ""

    def get_user_level(self, obj):
        return int(getattr(obj.user, "level", 1) or 1)

    def get_user_level_name(self, obj):
        level = int(getattr(obj.user, "level", 1) or 1)
        try:
            from apps.accounts.constants import LEVELS
            for item in LEVELS:
                if int(item.get("level", 0)) == level:
                    return item.get("name", "")
        except (ImportError, AttributeError, TypeError, ValueError):
            pass
        return ""

    def get_is_liked(self, obj):
        annotated = getattr(obj, "liked_by_me", None)
        if annotated is not None:
            return bool(annotated)
        request = self.context.get("request")
        if request and getattr(request.user, "is_authenticated", False):
            return CommunityLike.objects.filter(post=obj, user=request.user).exists()
        return False


class CommunityPostCreateSerializer(serializers.Serializer):
    """手动发帖入参。"""

    title = serializers.CharField(max_length=200, required=True)
    content = serializers.CharField(required=True)
    images = serializers.JSONField(required=False, default=list)
    category = serializers.ChoiceField(
        choices=POST_CATEGORY.choices, required=False, default=POST_CATEGORY.RECOMMEND
    )
    visibility = serializers.ChoiceField(
        choices=VISIBILITY.choices, required=False, default=VISIBILITY.PUBLIC
    )
    order_id = serializers.IntegerField(required=False, allow_null=True)

    def validate(self, attrs):
        passed, reason = check_content(f"{attrs.get('title', '')} {attrs.get('content', '')}")
        if not passed:
            raise serializers.ValidationError(reason)
        return attrs


class CommunityCommentSerializer(serializers.ModelSerializer):
    """评论输出，顶层评论附带 replies 实现楼中楼。"""

    user_id = serializers.IntegerField(source="user.pk", read_only=True)
    user_name = serializers.SerializerMethodField()
    parent_id = serializers.IntegerField(read_only=True)
    replies = serializers.SerializerMethodField()

    class Meta:
        model = CommunityComment
        fields = (
            "id",
            "post",
            "user_id",
            "user_name",
            "content",
            "parent_id",
            "replies",
            "created_at",
        )
        read_only_fields = fields

    def get_user_name(self, obj):
        return user_display_name(obj.user)

    def get_replies(self, obj):
        if obj.parent_id:
            return []
        children = getattr(obj, "prefetched_replies", None)
        if children is None:
            children = obj.replies.select_related("user").order_by("created_at")
        return [
            {
                "id": child.pk,
                "post": child.post_id,
                "user_id": child.user_id,
                "user_name": user_display_name(child.user),
                "content": child.content,
                "parent_id": child.parent_id,
                "replies": [],
                "created_at": child.created_at,
            }
            for child in children
        ]


class CommunityCommentCreateSerializer(serializers.Serializer):
    """发表评论入参。"""

    content = serializers.CharField(required=True)
    parent_id = serializers.IntegerField(required=False, allow_null=True)

    def validate_content(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("评论内容不能为空")
        passed, reason = check_content(value)
        if not passed:
            raise serializers.ValidationError(reason)
        return value
