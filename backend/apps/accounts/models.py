"""用户域数据模型。

所有模型继承 common.models.TimeStampedModel（由 backend-core 提供），
统一拥有 created_at / updated_at 字段。
"""

from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import UserManager as DjangoUserManager
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from common.models import TimeStampedModel


class UserManager(DjangoUserManager):
    """以手机号作为主登录标识的用户管理器。

    AbstractUser 的 username 仍保留（兼容原生管理后台），但注册/创建时
    自动用手机号填充，避免重复与空值冲突。
    """

    def _create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError('手机号不能为空')
        if not extra_fields.get('username'):
            extra_fields['username'] = phone
        user = self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, phone, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(phone, password, **extra_fields)

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', User.Role.ADMIN)
        if extra_fields.get('is_staff') is not True:
            raise ValueError('超级管理员必须设置 is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('超级管理员必须设置 is_superuser=True')
        return self._create_user(phone, password, **extra_fields)


class User(AbstractUser, TimeStampedModel):
    """统一用户表：手机号唯一，角色区分达人/商家/管理员。"""

    class Role(models.TextChoices):
        TALENT = 'talent', '达人'
        MERCHANT = 'merchant', '商家'
        ADMIN = 'admin', '管理员'

    class Status(models.TextChoices):
        ACTIVE = 'active', '正常'
        RESTRICTED = 'restricted', '受限'
        BANNED = 'banned', '封禁'

    # 覆盖 AbstractUser 的 username：保留字段但由管理器用手机号填充。
    username = models.CharField('用户名', max_length=150, unique=True, blank=True)

    phone = models.CharField(
        '手机号', max_length=20, unique=True, db_index=True,
        help_text='登录标识，唯一；不记录明文到日志',
    )
    role = models.CharField(
        '角色', max_length=16, choices=Role.choices,
        default=Role.TALENT, db_index=True,
    )
    level = models.PositiveSmallIntegerField(
        '等级', default=1, db_index=True,
        validators=[MinValueValidator(1), MaxValueValidator(9)],
        help_text='1-9 级，按累计完成订单数自动重算',
    )
    completed_orders = models.PositiveIntegerField(
        '累计完成订单数', default=0, db_index=True,
    )
    credit_score = models.PositiveSmallIntegerField('信用分', default=100)
    status = models.CharField(
        '账号状态', max_length=16, choices=Status.choices,
        default=Status.ACTIVE, db_index=True,
    )

    objects = UserManager()

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    class Meta(AbstractUser.Meta):
        verbose_name = '用户'
        verbose_name_plural = '用户'
        indexes = [
            models.Index(fields=['phone']),
            models.Index(fields=['role', 'status']),
            models.Index(fields=['level', 'completed_orders']),
        ]

    def __str__(self):
        # 不直接暴露完整手机号。
        return f'User#{self.pk} ({self.role})'


class UserProfile(TimeStampedModel):
    """达人资料与模卡信息。"""

    class Gender(models.TextChoices):
        UNKNOWN = 'unknown', '未知'
        MALE = 'male', '男'
        FEMALE = 'female', '女'

    class UserType(models.TextChoices):
        MOM = 'mom', '宝妈'
        STUDENT = 'student', '大学生'
        OFFICE = 'office', '白领'
        FREELANCER = 'freelancer', '自由职业'
        OTHER = 'other', '其他'

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='profile',
        verbose_name='用户',
    )
    nickname = models.CharField('昵称', max_length=64, blank=True, default='')
    avatar = models.CharField(
        '头像', max_length=255, blank=True, default='',
        help_text='头像地址 URL（兼容旧字段）',
    )
    gender = models.CharField(
        '性别', max_length=10, choices=Gender.choices,
        default=Gender.UNKNOWN, blank=True,
    )
    city = models.CharField('城市', max_length=64, blank=True, default='')
    style = models.CharField('风格标签', max_length=128, blank=True, default='')
    follower_count = models.PositiveIntegerField('粉丝数', default=0)

    # ---- 模卡基础资料（报名达人需补全） ----
    height_cm = models.PositiveSmallIntegerField(
        '身高 cm', null=True, blank=True,
        validators=[MinValueValidator(120), MaxValueValidator(220)],
    )
    weight_kg = models.DecimalField(
        '体重 kg', max_digits=5, decimal_places=1, null=True, blank=True,
    )
    age = models.PositiveSmallIntegerField(
        '年龄', null=True, blank=True,
        validators=[MinValueValidator(18), MaxValueValidator(70)],
    )
    age_hidden = models.BooleanField('年龄保密', default=False)
    bust_cm = models.PositiveSmallIntegerField(
        '胸围 cm', null=True, blank=True,
        validators=[MinValueValidator(50), MaxValueValidator(150)],
    )
    waist_cm = models.PositiveSmallIntegerField(
        '腰围 cm', null=True, blank=True,
        validators=[MinValueValidator(50), MaxValueValidator(150)],
    )
    hip_cm = models.PositiveSmallIntegerField(
        '臀围 cm', null=True, blank=True,
        validators=[MinValueValidator(50), MaxValueValidator(150)],
    )
    user_type = models.CharField(
        '用户类型', max_length=16, choices=UserType.choices,
        blank=True, default='',
    )

    # ---- 头像：WebP 二进制入库（与商品图一致的存储策略） ----
    avatar_data = models.BinaryField('头像数据（WebP）', null=True, blank=True)
    avatar_mime = models.CharField('头像 MIME', max_length=32, blank=True, default='')
    avatar_sha256 = models.CharField(
        '头像内容指纹', max_length=64, blank=True, default='', db_index=True,
    )
    avatar_updated_at = models.DateTimeField('头像更新时间', null=True, blank=True)

    class Meta:
        verbose_name = '用户资料'
        verbose_name_plural = '用户资料'

    def __str__(self):
        return f'Profile<{self.user_id}>'

    @property
    def avatar_url(self) -> str:
        """对外头像地址；未上传二进制头像时回退到旧 avatar 字段。"""
        if self.avatar_data:
            return f'/api/v1/accounts/avatars/{self.user_id}'
        return self.avatar or ''


class TalentPhoto(models.Model):
    """达人日常照：报名接单时必须上传，要求至少 6 张。

    存储策略与 ProductImage 一致：Pillow 转 WebP 后二进制入库，
    sha256 指纹配合 (user, sha256) 唯一约束做幂等，
    通过 /api/v1/accounts/photos/<id> 公开读取并长缓存。
    """

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='talent_photos',
        verbose_name='用户',
    )
    data = models.BinaryField('照片数据（WebP）')
    mime = models.CharField('MIME 类型', max_length=32, default='image/webp')
    width = models.PositiveIntegerField('宽度 px', default=0)
    height = models.PositiveIntegerField('高度 px', default=0)
    size_bytes = models.PositiveIntegerField('字节数', default=0)
    sha256 = models.CharField('内容指纹', max_length=64, db_index=True)
    sort = models.PositiveSmallIntegerField('排序', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = '达人日常照'
        verbose_name_plural = '达人日常照'
        ordering = ('sort', 'id')
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'sha256'], name='uniq_tphoto_user_sha',
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'sort'], name='tphoto_user_sort_idx'),
        ]

    def __str__(self):
        return f'TalentPhoto<{self.pk} user={self.user_id} {self.width}x{self.height}>'

    @property
    def url(self) -> str:
        return f'/api/v1/accounts/photos/{self.pk}'


class ShippingAddress(TimeStampedModel):
    """达人收货地址：一人一条，供商家寄送样品。"""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='shipping_address',
        verbose_name='用户',
    )
    receiver_name = models.CharField('收货人', max_length=32, blank=True, default='')
    phone = models.CharField('联系电话', max_length=20, blank=True, default='')
    province = models.CharField('省', max_length=32, blank=True, default='')
    city = models.CharField('市', max_length=32, blank=True, default='')
    district = models.CharField('区县', max_length=32, blank=True, default='')
    detail = models.CharField('详细地址', max_length=255, blank=True, default='')
    is_default = models.BooleanField('默认地址', default=True)

    class Meta:
        verbose_name = '收货地址'
        verbose_name_plural = '收货地址'

    def __str__(self):
        return f'Address<{self.user_id}>'


class AlipayAccount(TimeStampedModel):
    """支付宝实名账户。提现前必须 status=verified。"""

    class Status(models.TextChoices):
        PENDING = 'pending', '待审核'
        VERIFIED = 'verified', '已认证'
        REJECTED = 'rejected', '已拒绝'

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='alipay_account',
        verbose_name='用户',
    )
    real_name = models.CharField(
        '支付宝真实姓名', max_length=64,
        help_text='实名敏感信息，存储层加密',
    )
    alipay_account = models.CharField(
        '支付宝账号', max_length=128, db_index=True,
        help_text='手机号或邮箱；资金相关查询走索引',
    )
    phone = models.CharField(
        '支付宝绑定手机号', max_length=20, blank=True, default='',
        help_text='选填；与实名账号关联的预留手机号',
    )
    verified_at = models.DateTimeField('认证时间', null=True, blank=True)
    status = models.CharField(
        '认证状态', max_length=16, choices=Status.choices,
        default=Status.PENDING, db_index=True,
    )

    class Meta:
        verbose_name = '支付宝账户'
        verbose_name_plural = '支付宝账户'
        indexes = [
            models.Index(fields=['alipay_account']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f'AlipayAccount<{self.user_id}>'


class UserLevelSnapshot(TimeStampedModel):
    """等级变更历史快照，升级时写入。"""

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='level_snapshots',
        verbose_name='用户',
    )
    level = models.PositiveSmallIntegerField(
        '达到等级',
        validators=[MinValueValidator(1), MaxValueValidator(9)],
    )
    reached_at = models.DateTimeField('达到时间', default=timezone.now, db_index=True)

    class Meta:
        verbose_name = '等级快照'
        verbose_name_plural = '等级快照'
        ordering = ['-reached_at']
        indexes = [
            models.Index(fields=['user', '-reached_at']),
        ]

    def __str__(self):
        return f'Snapshot<{self.user_id}-Lv{self.level}>'


class OrderCompletionLog(models.Model):
    """订单完成幂等记录：同一订单只累加一次完成单数。

    订单完成信号可能因重试或人工重发被触发多次，用 order_id 唯一约束兜底，
    避免达人完成单数与等级被重复累加。
    """

    order_id = models.BigIntegerField('订单ID', unique=True, db_index=True)
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='order_completion_logs',
        verbose_name='达人',
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = '订单完成记录'
        verbose_name_plural = '订单完成记录'
        ordering = ['-created_at']

    def __str__(self):
        return f'OrderCompletion<{self.order_id}>'
