from django.conf import settings
from django.db import models

from common.models import TimeStampedModel

from .constants import CONTENT_STATUS, POST_CATEGORY, VISIBILITY


class CommunityPost(TimeStampedModel):
    """社区帖子。接单完成后由系统默认公开自动发布，达人也可手动发帖。"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="community_posts",
        verbose_name="发布用户",
    )
    # 使用字符串引用，避免强依赖并行开发的 tasks app
    order = models.ForeignKey(
        "tasks.Order",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="community_posts",
        verbose_name="关联订单",
    )
    title = models.CharField("标题", max_length=200)
    content = models.TextField("正文")
    images = models.JSONField("图片列表", default=list, blank=True)
    category = models.CharField(
        "频道", max_length=32, choices=POST_CATEGORY.choices, default=POST_CATEGORY.RECOMMEND
    )
    visibility = models.CharField(
        "可见范围", max_length=16, choices=VISIBILITY.choices, default=VISIBILITY.PUBLIC
    )
    is_auto = models.BooleanField("是否自动生成", default=False)
    content_status = models.CharField(
        "审核状态", max_length=16, choices=CONTENT_STATUS.choices, default=CONTENT_STATUS.APPROVED
    )
    like_count = models.PositiveIntegerField("点赞数", default=0)
    comment_count = models.PositiveIntegerField("评论数", default=0)

    class Meta:
        db_table = "community_post"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["category", "visibility", "created_at"],
                name="idx_cpost_cat_vis_created",
            ),
            models.Index(fields=["user", "created_at"], name="idx_cpost_user_created"),
        ]
        verbose_name = "社区帖子"
        verbose_name_plural = "社区帖子"

    def __str__(self):
        return f"#{self.pk} {self.title}"


class CommunityComment(models.Model):
    """社区评论，parent 为空则是楼层，否则为楼中楼回复。"""

    post = models.ForeignKey(
        CommunityPost, on_delete=models.CASCADE, related_name="comments", verbose_name="帖子"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="community_comments",
        verbose_name="评论用户",
    )
    content = models.TextField("评论内容")
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="replies",
        verbose_name="父评论",
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        db_table = "community_comment"
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["post", "created_at"], name="idx_ccomment_post_created"),
        ]
        verbose_name = "社区评论"
        verbose_name_plural = "社区评论"

    def __str__(self):
        return f"#{self.pk} {self.user_id}: {self.content[:30]}"


class CommunityLike(models.Model):
    """社区点赞，post + user 联合唯一防止重复点赞。"""

    post = models.ForeignKey(
        CommunityPost, on_delete=models.CASCADE, related_name="likes", verbose_name="帖子"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="community_likes",
        verbose_name="点赞用户",
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        db_table = "community_like"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["post", "user"], name="uniq_clike_post_user"),
        ]
        # 联合唯一约束本身即 (post, user) 索引，不重复创建冗余索引
        verbose_name = "社区点赞"
        verbose_name_plural = "社区点赞"

    def __str__(self):
        return f"#{self.pk} post={self.post_id} user={self.user_id}"
