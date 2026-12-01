"""运营域后台注册。审计日志只读，避免后台改日志破坏留痕。"""
from django.contrib import admin

from .models import AuditLog, Notice


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "level", "is_pinned", "is_active", "published_at")
    list_filter = ("level", "is_pinned", "is_active")
    search_fields = ("title", "content")
    ordering = ("-is_pinned", "-published_at")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at", "actor_name", "action", "target_type", "target_id", "summary")
    list_filter = ("action", "target_type")
    search_fields = ("summary", "actor_name", "target_id")
    ordering = ("-created_at",)

    def has_add_permission(self, request):  # noqa: D102
        return False

    def has_change_permission(self, request, obj=None):  # noqa: D102
        return False

    def has_delete_permission(self, request, obj=None):  # noqa: D102
        return False
