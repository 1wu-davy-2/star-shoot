"""任务域 DRF 序列化器。"""
from django.utils import timezone
from rest_framework import serializers

from .constants import APPLY_STATUS, ORDER_STATUS, TASK_STATUS, TASK_TYPE
from .models import Order, OrderTimeline, Task, TaskApplication


def _display_name(user):
    """优先取 UserProfile.nickname，其次用户名 / 手机号。"""
    profile = getattr(user, 'profile', None)
    nickname = getattr(profile, 'nickname', '') if profile is not None else ''
    if nickname:
        return nickname
    for attr in ('nickname', 'username', 'phone'):
        value = getattr(user, attr, None)
        if value:
            return str(value)
    return str(user.pk)


class TaskBriefSerializer(serializers.ModelSerializer):
    """任务简要信息，嵌套在报名 / 订单详情中。

    必须带 cover_url：我的任务 / 用户主页的报名列表都用它渲染缩略图，
    缺这个字段会导致列表只显示占位图标。
    """

    type_label = serializers.CharField(source='get_type_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    cover_url = serializers.SerializerMethodField()
    image_count = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = (
            'id', 'title', 'category', 'type', 'type_label', 'commission',
            'quantity', 'deadline', 'requirement', 'images', 'cover_url',
            'image_count', 'status', 'status_label', 'max_applicants', 'created_at',
        )
        read_only_fields = fields

    def get_cover_url(self, obj):
        imgs = list(obj.product_images.all()[:1])
        return imgs[0].url if imgs else ''

    def get_image_count(self, obj):
        return len(obj.product_images.all())


class TaskSerializer(serializers.ModelSerializer):
    """任务列表 / 详情。"""

    type_label = serializers.CharField(source='get_type_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    applicant_count = serializers.IntegerField(
        source='applications.count', read_only=True,
    )
    accepted_count = serializers.IntegerField(
        source='orders.count', read_only=True,
    )
    remaining_quantity = serializers.SerializerMethodField()
    cover_url = serializers.SerializerMethodField()
    image_urls = serializers.SerializerMethodField()
    image_count = serializers.SerializerMethodField()
    applied = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = (
            'id', 'user', 'title', 'category', 'type', 'type_label',
            'commission', 'quantity', 'deadline', 'requirement', 'images',
            'cover_url', 'image_urls', 'image_count',
            'min_photos', 'require_video', 'reference_images', 'reference_links',
            'max_applicants', 'status', 'status_label', 'applicant_count',
            'accepted_count', 'remaining_quantity', 'applied', 'reviewed_at',
            'review_note', 'created_at', 'updated_at',
        )
        read_only_fields = (
            'id', 'user', 'status', 'reviewed_at', 'review_note',
            'created_at', 'updated_at',
        )

    def get_applied(self, obj):
        """当前用户是否已报名该任务。

        优先用列表查询时注解的 `_applied`（一次查询解决，避免 N+1）；
        详情等未注解场景退回单条 exists()。
        """
        cached = getattr(obj, '_applied', None)
        if cached is not None:
            return bool(cached)
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if user is None or not getattr(user, 'is_authenticated', False):
            return False
        return TaskApplication.objects.filter(task=obj, user=user).exists()

    def get_cover_url(self, obj):
        imgs = list(obj.product_images.all()[:1])
        return imgs[0].url if imgs else ''

    def get_image_urls(self, obj):
        return [i.url for i in obj.product_images.all()]

    def get_image_count(self, obj):
        return len(obj.product_images.all())

    def get_remaining_quantity(self, obj):
        return max(0, (obj.quantity or 0) - (obj.orders.count() if obj.pk else 0))


class TaskCreateSerializer(serializers.ModelSerializer):
    """商家发布任务。状态由服务端强制置为 pending_review。"""

    images = serializers.ListField(
        child=serializers.JSONField(), required=False, allow_empty=True,
    )
    type = serializers.ChoiceField(choices=TASK_TYPE.choices, default=TASK_TYPE.SHIP)

    class Meta:
        model = Task
        fields = (
            'title', 'category', 'type', 'commission', 'quantity',
            'deadline', 'requirement', 'images', 'max_applicants',
            'min_photos', 'require_video', 'reference_images', 'reference_links',
        )

    def validate_title(self, value):
        value = (value or '').strip()
        if not value:
            raise serializers.ValidationError('任务标题不能为空')
        return value

    def validate_commission(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError('佣金必须大于 0')
        return value

    def validate_quantity(self, value):
        if value is not None and value < 1:
            raise serializers.ValidationError('招募人数至少为 1')
        return value

    def validate_min_photos(self, value):
        if value is not None and (value < 1 or value > 20):
            raise serializers.ValidationError('最少返图数量需在 1-20 之间')
        return value

    def validate_reference_links(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('参考链接格式不正确')
        result = []
        for item in value:
            if not isinstance(item, dict):
                raise serializers.ValidationError('参考链接需包含 platform 与 url')
            platform = str(item.get('platform') or '').strip()
            url = str(item.get('url') or '').strip()
            if not platform or not url:
                raise serializers.ValidationError('参考链接的 platform 与 url 均不能为空')
            if not (url.startswith('http://') or url.startswith('https://')):
                raise serializers.ValidationError('参考链接必须以 http:// 或 https:// 开头')
            result.append({'platform': platform[:32], 'url': url[:500]})
        return result

    def validate_deadline(self, value):
        if value and value <= timezone.now():
            raise serializers.ValidationError('报名时间必须晚于当前时间')
        return value

    def validate_images(self, value):
        if value is None:
            return []
        if not isinstance(value, list):
            raise serializers.ValidationError('图片必须为数组')
        return value


class TaskReviewSerializer(serializers.Serializer):
    """平台审核任务：通过 → recruiting，驳回 → closed。"""

    approved = serializers.BooleanField(required=True)
    note = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_note(self, value):
        value = (value or '').strip()
        if len(value) > 500:
            raise serializers.ValidationError('审核备注最长 500 字')
        return value


class ApplySerializer(serializers.Serializer):
    """达人报名请求体。"""

    note = serializers.CharField(required=False, allow_blank=True, default='')


class TaskApplicationSerializer(serializers.ModelSerializer):
    """报名记录列表 / 详情。"""

    status_label = serializers.CharField(source='get_status_display', read_only=True)
    task = TaskBriefSerializer(read_only=True)
    user_id = serializers.IntegerField(read_only=True)
    username = serializers.SerializerMethodField()

    class Meta:
        model = TaskApplication
        fields = (
            'id', 'task', 'user_id', 'username', 'status', 'status_label',
            'note', 'applied_at', 'decided_at',
        )
        read_only_fields = fields

    def get_username(self, obj):
        return _display_name(obj.user)


class OrderTimelineSerializer(serializers.ModelSerializer):
    """订单流转轨迹。"""

    from_status_label = serializers.SerializerMethodField()
    to_status_label = serializers.SerializerMethodField()
    operator_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = OrderTimeline
        fields = (
            'id', 'from_status', 'from_status_label', 'to_status',
            'to_status_label', 'operator_id', 'note', 'created_at',
        )
        read_only_fields = fields

    def get_from_status_label(self, obj):
        return dict(ORDER_STATUS.choices).get(obj.from_status, obj.from_status)

    def get_to_status_label(self, obj):
        return dict(ORDER_STATUS.choices).get(obj.to_status, obj.to_status)


class OrderSerializer(serializers.ModelSerializer):
    """订单列表 / 详情，按视角补充商家与达人信息。"""

    status_label = serializers.CharField(source='get_status_display', read_only=True)
    task = TaskBriefSerializer(read_only=True)
    talent_id = serializers.IntegerField(read_only=True)
    talent_name = serializers.SerializerMethodField()
    merchant_id = serializers.IntegerField(source='task.user_id', read_only=True)
    timeline = OrderTimelineSerializer(many=True, read_only=True)
    application_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Order
        fields = (
            'id', 'task', 'talent_id', 'talent_name', 'merchant_id',
            'application_id', 'status', 'status_label', 'ship_no',
            'ship_company', 'return_no', 'submitted_images', 'note',
            'submitted_at', 'completed_at', 'created_at', 'updated_at',
            'timeline',
        )
        read_only_fields = fields

    def get_talent_name(self, obj):
        return _display_name(obj.talent)


class SubmitOrderSerializer(serializers.Serializer):
    """达人提交成片。"""

    images = serializers.ListField(child=serializers.JSONField(), allow_empty=False)
    note = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_images(self, value):
        if not value:
            raise serializers.ValidationError('请至少上传一张成片图片')
        self._validate_against_task(value)
        return value

    def _validate_against_task(self, value):
        """按商家配置校验返图数量与视频要求。"""
        order = self.context.get('order')
        if order is None:
            return
        task = order.task
        photos = [x for x in value if not (isinstance(x, dict) and x.get('type') == 'video')]
        videos = [x for x in value if isinstance(x, dict) and x.get('type') == 'video']
        min_photos = task.min_photos or 1
        if len(photos) < min_photos:
            raise serializers.ValidationError(
                f'请至少上传 {min_photos} 张图片（当前 {len(photos)} 张）',
            )
        if task.require_video and not videos:
            raise serializers.ValidationError('该任务要求上传视频，请补充视频文件')


class MarkReturnedSerializer(serializers.Serializer):
    """达人填写寄回单号。"""

    return_no = serializers.CharField(max_length=128)
    note = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_return_no(self, value):
        value = (value or '').strip()
        if not value:
            raise serializers.ValidationError('请填写寄回单号')
        return value


class ShipOrderSerializer(serializers.Serializer):
    """商家填写发货单号：单号与快递公司均为必填。"""

    ship_no = serializers.CharField(
        max_length=128, required=True, allow_blank=False, trim_whitespace=True,
    )
    ship_company = serializers.CharField(
        max_length=64, required=True, allow_blank=False, trim_whitespace=True,
    )

    def validate_ship_no(self, value):
        value = (value or '').strip()
        if not value:
            raise serializers.ValidationError('请填写发货单号')
        if len(value) < 4:
            raise serializers.ValidationError('发货单号至少 4 位')
        if ' ' in value:
            raise serializers.ValidationError('发货单号不能包含空格')
        return value

    def validate_ship_company(self, value):
        value = (value or '').strip()
        if not value:
            raise serializers.ValidationError('请填写快递公司')
        if len(value) < 2:
            raise serializers.ValidationError('快递公司名称至少 2 个字符')
        return value


class EmptySerializer(serializers.Serializer):
    """无需请求体的操作（开始拍摄、确认完成）。"""
