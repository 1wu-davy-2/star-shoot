from django.contrib import admin

from .models import CommunityComment, CommunityLike, CommunityPost


@admin.register(CommunityPost)
class CommunityPostAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "user",
        "category",
        "visibility",
        "is_auto",
        "content_status",
        "like_count",
        "comment_count",
        "created_at",
    )
    list_filter = ("category", "visibility", "is_auto", "content_status")
    search_fields = ("title", "content")
    date_hierarchy = "created_at"


@admin.register(CommunityComment)
class CommunityCommentAdmin(admin.ModelAdmin):
    list_display = ("id", "post", "user", "parent", "content", "created_at")
    search_fields = ("content",)
    date_hierarchy = "created_at"


@admin.register(CommunityLike)
class CommunityLikeAdmin(admin.ModelAdmin):
    list_display = ("id", "post", "user", "created_at")
    date_hierarchy = "created_at"
