"""运营域序列化器。"""
from __future__ import annotations

from rest_framework import serializers

from .constants import NOTICE_LEVEL
from .models import AuditLog, Notice


class NoticeSerializer(serializers.ModelSerializer):
    """公告输出（前台列表/详情、后台列表共用）。"""

    level_display = serializers.CharField(source="get_level_display", read_only=True)
    created_by_id = serializers.IntegerField(read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Notice
        fields = (
            "id",
            "title",
            "content",
            "level",
            "level_display",
            "is_pinned",
            "is_active",
            "published_at",
            "created_by_id",
            "created_by_name",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_created_by_name(self, obj):
        from .models import actor_display_name

        return actor_display_name(obj.created_by)


class NoticeWriteSerializer(serializers.ModelSerializer):
    """公告新建/修改入参。"""

    class Meta:
        model = Notice
        fields = ("title", "content", "level", "is_pinned", "is_active", "published_at")
        extra_kwargs = {
            "title": {"required": True},
            "content": {"required": True},
            "level": {"required": False},
            "is_pinned": {"required": False},
            "is_active": {"required": False},
            "published_at": {"required": False},
        }

    def validate_title(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("标题不能为空")
        return value

    def validate_content(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("正文不能为空")
        return value

    def validate_level(self, value):
        if value not in NOTICE_LEVEL.values:
            raise serializers.ValidationError("公告级别不合法")
        return value


class AuditLogSerializer(serializers.ModelSerializer):
    """审计日志输出。"""

    actor_id = serializers.IntegerField(read_only=True)
    action_display = serializers.CharField(source="get_action_display", read_only=True)

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "actor_id",
            "actor_name",
            "action",
            "action_display",
            "target_type",
            "target_id",
            "summary",
            "changes",
            "ip",
            "user_agent",
            "created_at",
        )
        read_only_fields = fields
