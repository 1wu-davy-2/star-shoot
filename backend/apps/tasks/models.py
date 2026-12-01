"""任务域数据模型：任务、报名、订单、订单状态流转轨迹。"""
from django.conf import settings
from django.db import models

from common.models import TimeStampedModel

from .constants import APPLY_STATUS, ORDER_STATUS, TASK_STATUS, TASK_TYPE


class Task(TimeStampedModel):
    """商家发布的寄拍/赠拍任务。"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='merchant_tasks',
        verbose_name='发布商家',
    )
    title = models.CharField('任务标题', max_length=200)
    category = models.CharField('商品类目', max_length=64, db_index=True)
    type = models.CharField(
        '任务类型', max_length=16, choices=TASK_TYPE.choices,
        default=TASK_TYPE.SHIP, db_index=True,
    )
    commission = models.DecimalField('佣金', max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField('招募人数', default=1)
    deadline = models.DateTimeField('报名截止时间', db_index=True)
    requirement = models.TextField('任务要求', blank=True, default='')
    images = models.JSONField('任务图片', default=list, blank=True)
    # 拍摄交付要求（商家可配置）
    min_photos = models.PositiveIntegerField(
        '最少返图数量', default=3,
        help_text='达人提交成片时至少需要上传的图片数量',
    )
    require_video = models.BooleanField('是否需要视频', default=False)
    reference_images = models.JSONField('拍照参考样式图', default=list, blank=True)
    reference_links = models.JSONField(
        '参考平台链接', default=list, blank=True,
        help_text='结构：[{platform, url}]，前端可点击跳转或复制',
    )
    max_applicants = models.PositiveIntegerField(
        '最多报名人数', default=50,
        help_text='报名人数达到上限后不再接受新报名',
    )
    status = models.CharField(
        '任务状态', max_length=32, choices=TASK_STATUS.choices,
        default=TASK_STATUS.PENDING_REVIEW, db_index=True,
    )
    reviewed_at = models.DateTimeField('审核时间', null=True, blank=True)
    review_note = models.TextField('审核备注', blank=True, default='')

    class Meta:
        verbose_name = '任务'
        verbose_name_plural = '任务'
        ordering = ('-created_at',)
        indexes = [
            models.Index(fields=['status', '-created_at'], name='task_status_created_idx'),
            models.Index(fields=['category', 'status'], name='task_category_status_idx'),
        ]

    def __str__(self):
        return f'#{self.pk} {self.title}'


class TaskApplication(models.Model):
    """达人报名记录；同一任务同一用户仅能报名一次。"""

    task = models.ForeignKey(
        Task, on_delete=models.CASCADE, related_name='applications',
        verbose_name='任务',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='task_applications', verbose_name='报名达人',
    )
    status = models.CharField(
        '报名状态', max_length=16, choices=APPLY_STATUS.choices,
        default=APPLY_STATUS.PENDING, db_index=True,
    )
    note = models.TextField('报名备注', blank=True, default='')
    applied_at = models.DateTimeField('报名时间', auto_now_add=True)
    decided_at = models.DateTimeField('审核时间', null=True, blank=True)

    class Meta:
        verbose_name = '任务报名'
        verbose_name_plural = '任务报名'
        ordering = ('-applied_at',)
        constraints = [
            models.UniqueConstraint(
                fields=('task', 'user'), name='uniq_task_application_task_user',
            ),
        ]
        indexes = [
            models.Index(fields=['status', '-applied_at'], name='apply_status_applied_idx'),
            models.Index(fields=['user', '-applied_at'], name='apply_user_applied_idx'),
        ]

    def __str__(self):
        return f'#{self.pk} {self.task_id}<-{self.user_id} ({self.status})'


class Order(TimeStampedModel):
    """履约订单：报名通过派单后生成，按状态机逐步流转。"""

    task = models.ForeignKey(
        Task, on_delete=models.CASCADE, related_name='orders', verbose_name='任务',
    )
    talent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='talent_orders', verbose_name='接单达人',
    )
    application = models.OneToOneField(
        TaskApplication, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='order', verbose_name='来源报名',
    )
    status = models.CharField(
        '订单状态', max_length=16, choices=ORDER_STATUS.choices,
        default=ORDER_STATUS.APPLIED, db_index=True,
    )
    ship_no = models.CharField('商家发货单号', max_length=128, blank=True, default='')
    ship_company = models.CharField('发货快递公司', max_length=64, blank=True, default='')
    return_no = models.CharField('达人寄回单号', max_length=128, blank=True, default='')
    submitted_images = models.JSONField('提交成片', default=list, blank=True)
    note = models.TextField('订单备注', blank=True, default='')
    submitted_at = models.DateTimeField('提交成片时间', null=True, blank=True)
    completed_at = models.DateTimeField('完成时间', null=True, blank=True)

    class Meta:
        verbose_name = '订单'
        verbose_name_plural = '订单'
        ordering = ('-created_at',)
        indexes = [
            models.Index(fields=['status', '-created_at'], name='order_status_created_idx'),
            models.Index(fields=['talent', '-created_at'], name='order_talent_created_idx'),
            models.Index(fields=['task', 'status'], name='order_task_status_idx'),
        ]

    def __str__(self):
        return f'#{self.pk} {self.status} (task={self.task_id}, talent={self.talent_id})'


class OrderTimeline(models.Model):
    """订单每次状态变更的留痕记录。"""

    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='timeline', verbose_name='订单',
    )
    from_status = models.CharField(
        '原状态', max_length=16, choices=ORDER_STATUS.choices, blank=True, default='',
    )
    to_status = models.CharField('新状态', max_length=16, choices=ORDER_STATUS.choices)
    operator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='order_operations', verbose_name='操作人',
    )
    note = models.TextField('操作说明', blank=True, default='')
    created_at = models.DateTimeField('发生时间', auto_now_add=True)

    class Meta:
        verbose_name = '订单轨迹'
        verbose_name_plural = '订单轨迹'
        ordering = ('created_at', 'id')
        indexes = [
            models.Index(fields=['order', 'created_at'], name='timeline_order_created_idx'),
        ]

    def __str__(self):
        return f'#{self.pk} order={self.order_id} {self.from_status}->{self.to_status}'


class ProductImage(models.Model):
    """商品/任务图片：以「无损 WebP」二进制直接存入数据库。

    设计说明：
    - 入库前统一等比缩放到最长边 <= 1200px，再用 WebP lossless 编码，
      像素完全无损，同时显著小于原始 JPEG/PNG；
    - sha256 记录内容指纹，配合 (task, sha256) 唯一约束做幂等，
      同一张图重复导入不会产生脏数据；
    - 通过 /api/v1/tasks/images/<id> 读取，带长缓存头，前端可直接当 URL 用。
    """

    task = models.ForeignKey(
        Task, on_delete=models.CASCADE, related_name='product_images',
        verbose_name='任务',
    )
    data = models.BinaryField('图片数据（无损 WebP）')
    mime = models.CharField('MIME 类型', max_length=32, default='image/webp')
    width = models.PositiveIntegerField('宽度 px', default=0)
    height = models.PositiveIntegerField('高度 px', default=0)
    size_bytes = models.PositiveIntegerField('字节数', default=0)
    sha256 = models.CharField('内容指纹', max_length=64, db_index=True)
    source_url = models.URLField('来源地址', max_length=500, blank=True, default='')
    alt = models.CharField('图片说明', max_length=200, blank=True, default='')
    sort = models.PositiveSmallIntegerField('排序', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = '商品图片'
        verbose_name_plural = '商品图片'
        ordering = ('sort', 'id')
        constraints = [
            models.UniqueConstraint(
                fields=['task', 'sha256'], name='uniq_pimg_task_sha',
            ),
        ]
        indexes = [
            models.Index(fields=['task', 'sort'], name='pimg_task_sort_idx'),
        ]

    def __str__(self):
        return f'ProductImage<{self.pk} task={self.task_id} {self.width}x{self.height}>'

    @property
    def url(self) -> str:
        """对外访问路径（相对 API 前缀，前端直接拼到 /api/v1 之后）。"""
        return f'/api/v1/tasks/images/{self.pk}'


class UploadAsset(models.Model):
    """通用上传素材：拍摄参考图、达人成片图片与视频。

    与 TalentPhoto / ProductImage 分开，因为参考图在任务创建前就要上传，
    成片与视频也不属于商品图。图片统一转无损 WebP，视频原样存储。
    通过 /api/v1/tasks/uploads/<id> 公开读取（带 ETag + 长缓存）。
    """

    KIND_REFERENCE = 'reference'
    KIND_SUBMISSION = 'submission'
    KIND_CHOICES = ((KIND_REFERENCE, '参考素材'), (KIND_SUBMISSION, '交付成片'))

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='upload_assets', verbose_name='上传者',
    )
    kind = models.CharField('用途', max_length=16, choices=KIND_CHOICES, default=KIND_REFERENCE)
    data = models.BinaryField('文件数据')
    mime = models.CharField('MIME', max_length=48)
    asset_type = models.CharField('类型', max_length=8, default='image')
    width = models.PositiveIntegerField('宽度 px', default=0)
    height = models.PositiveIntegerField('高度 px', default=0)
    size_bytes = models.PositiveIntegerField('字节数', default=0)
    sha256 = models.CharField('内容指纹', max_length=64, db_index=True)
    created_at = models.DateTimeField('上传时间', auto_now_add=True)

    class Meta:
        verbose_name = '上传素材'
        verbose_name_plural = '上传素材'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'sha256'], name='uniq_asset_user_sha256',
            ),
        ]
        ordering = ('-created_at',)

    def __str__(self):
        return f'UploadAsset<{self.pk} {self.asset_type}/{self.kind}>'
