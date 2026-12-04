"""用户域序列化器。"""

from decimal import Decimal

from django.contrib.auth import authenticate
from rest_framework import serializers

from .constants import LEVELS, get_level_by_orders
from .models import AlipayAccount, ShippingAddress, TalentPhoto, User, UserProfile
from .services import build_readiness, verify_email_code

PHONE_RE = r'^1[3-9]\d{9}$'


class RegisterSerializer(serializers.Serializer):
    phone = serializers.RegexField(PHONE_RE, max_length=20, label='手机号')
    email = serializers.EmailField(max_length=254, label='邮箱')
    code = serializers.CharField(max_length=6, write_only=True, label='邮箱验证码')
    password = serializers.CharField(
        min_length=6, max_length=128, write_only=True,
        style={'input_type': 'password'}, label='密码',
    )
    role = serializers.ChoiceField(
        choices=[User.Role.TALENT, User.Role.MERCHANT],
        default=User.Role.TALENT, label='角色',
    )

    def validate_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError('该手机号已注册')
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('该邮箱已注册')
        return value

    def validate(self, attrs):
        # 管理员账号不允许通过公开注册接口创建。
        if attrs.get('role') not in (User.Role.TALENT, User.Role.MERCHANT):
            raise serializers.ValidationError('不支持的角色')
        # 验证码走邮箱；手机号仍必填并做格式/唯一性校验。
        if not verify_email_code(attrs['email'], attrs['code']):
            raise serializers.ValidationError('邮箱验证码错误或已过期')
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            phone=validated_data['phone'],
            email=validated_data['email'],
            password=validated_data['password'],
            role=validated_data['role'],
        )
        # 注册即建立空资料，便于 /me 与资料补全接口统一读写。
        UserProfile.objects.create(user=user, nickname=user.phone[-4:])
        return user


class LoginSerializer(serializers.Serializer):
    phone = serializers.RegexField(PHONE_RE, max_length=20, label='手机号')
    password = serializers.CharField(
        write_only=True, style={'input_type': 'password'}, label='密码',
    )

    def validate(self, attrs):
        user = authenticate(
            request=self.context.get('request'),
            phone=attrs['phone'],
            password=attrs['password'],
        )
        if user is None:
            raise serializers.ValidationError('手机号或密码错误')
        if user.status == User.Status.BANNED:
            raise serializers.ValidationError('账号已被封禁')
        if not user.is_active:
            raise serializers.ValidationError('账号不可用')
        attrs['user'] = user
        return attrs


class MeSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    level_name = serializers.SerializerMethodField()
    commission_bonus = serializers.SerializerMethodField()
    nickname = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    gender = serializers.SerializerMethodField()
    city = serializers.SerializerMethodField()
    style = serializers.SerializerMethodField()
    follower_count = serializers.SerializerMethodField()
    alipay_verified = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id', 'phone', 'role', 'role_display', 'level', 'level_name',
            'completed_orders', 'credit_score', 'status', 'commission_bonus',
            'nickname', 'avatar', 'gender', 'city', 'style', 'follower_count',
            'alipay_verified', 'date_joined',
        )
        read_only_fields = fields

    def get_level_name(self, obj):
        return get_level_by_orders(obj.completed_orders)['name']

    def get_commission_bonus(self, obj):
        return str(get_level_by_orders(obj.completed_orders)['commission_bonus'])

    def _profile(self, obj):
        if not hasattr(obj, 'profile'):
            return None
        return obj.profile

    def get_nickname(self, obj):
        p = self._profile(obj)
        return p.nickname if p else ''

    def get_avatar(self, obj):
        p = self._profile(obj)
        return p.avatar_url if p else ''

    def get_gender(self, obj):
        p = self._profile(obj)
        return p.gender if p else ''

    def get_city(self, obj):
        p = self._profile(obj)
        return p.city if p else ''

    def get_style(self, obj):
        p = self._profile(obj)
        return p.style if p else ''

    def get_follower_count(self, obj):
        p = self._profile(obj)
        return p.follower_count if p else 0

    def get_alipay_verified(self, obj):
        if not hasattr(obj, 'alipay_account'):
            return False
        return obj.alipay_account.status == AlipayAccount.Status.VERIFIED


class AlipaySerializer(serializers.ModelSerializer):
    class Meta:
        model = AlipayAccount
        fields = ('real_name', 'alipay_account', 'phone', 'status', 'verified_at')
        read_only_fields = ('status', 'verified_at')

    def validate_real_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('支付宝真实姓名不能为空')
        return value

    def validate_alipay_account(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('支付宝账号不能为空')
        return value


class UserProfileReadSerializer(serializers.ModelSerializer):
    """资料读取：只暴露模卡字段，并附带头像对外地址。"""

    avatar = serializers.CharField(source='avatar_url', read_only=True)
    user_type_display = serializers.CharField(
        source='get_user_type_display', read_only=True,
    )

    class Meta:
        model = UserProfile
        fields = (
            'nickname', 'gender', 'city', 'style', 'avatar',
            'height_cm', 'weight_kg', 'age', 'age_hidden',
            'bust_cm', 'waist_cm', 'hip_cm',
            'user_type', 'user_type_display',
        )
        read_only_fields = fields


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """资料更新：只允许改模卡相关字段，数值范围在此集中校验。"""

    height_cm = serializers.IntegerField(
        min_value=120, max_value=220, required=False, allow_null=True,
    )
    weight_kg = serializers.DecimalField(
        max_digits=5, decimal_places=1, min_value=Decimal('30'),
        max_value=Decimal('200'), required=False, allow_null=True,
    )
    age = serializers.IntegerField(
        min_value=18, max_value=70, required=False, allow_null=True,
    )
    bust_cm = serializers.IntegerField(
        min_value=50, max_value=150, required=False, allow_null=True,
    )
    waist_cm = serializers.IntegerField(
        min_value=50, max_value=150, required=False, allow_null=True,
    )
    hip_cm = serializers.IntegerField(
        min_value=50, max_value=150, required=False, allow_null=True,
    )

    class Meta:
        model = UserProfile
        fields = (
            'height_cm', 'weight_kg', 'age', 'age_hidden',
            'bust_cm', 'waist_cm', 'hip_cm', 'user_type',
        )

    def validate_user_type(self, value):
        allowed = {choice.value for choice in UserProfile.UserType}
        if value in ('', None):
            return ''
        if value not in allowed:
            raise serializers.ValidationError('不支持的用户类型')
        return value


class TalentPhotoSerializer(serializers.ModelSerializer):
    """日常照读取：前端直接用 url 展示，二进制不返回。"""

    url = serializers.CharField(read_only=True)

    class Meta:
        model = TalentPhoto
        fields = ('id', 'url', 'width', 'height', 'size_bytes', 'sort', 'created_at')
        read_only_fields = fields


class ShippingAddressSerializer(serializers.ModelSerializer):
    """收货地址读写；PUT 支持部分字段更新。"""

    class Meta:
        model = ShippingAddress
        fields = (
            'receiver_name', 'phone', 'province', 'city', 'district',
            'detail', 'is_default',
        )


class ReadinessSerializer(serializers.Serializer):
    """报名资格：ready 为 True 才可报名。"""

    ready = serializers.BooleanField()
    missing = serializers.ListField(child=serializers.CharField())

    @staticmethod
    def build(user):
        return build_readiness(user)


class LevelRuleSerializer(serializers.Serializer):
    level = serializers.IntegerField()
    name = serializers.CharField()
    min_orders = serializers.IntegerField()
    max_orders = serializers.IntegerField(allow_null=True)
    benefits = serializers.CharField()
    commission_bonus = serializers.DecimalField(
        max_digits=5, decimal_places=2, coerce_to_string=False,
    )
    commission_bonus_percent = serializers.SerializerMethodField()

    def get_commission_bonus_percent(self, obj):
        return int(obj['commission_bonus'] * 100)


class LevelSerializer(serializers.Serializer):
    """等级规则 + 当前用户进度。"""

    levels = LevelRuleSerializer(many=True)
    current_level = serializers.IntegerField()
    current_level_name = serializers.CharField()
    completed_orders = serializers.IntegerField()
    next_level = serializers.IntegerField(allow_null=True)
    next_level_name = serializers.CharField(allow_null=True)
    orders_to_next_level = serializers.IntegerField(allow_null=True)
    commission_bonus = serializers.DecimalField(
        max_digits=5, decimal_places=2, coerce_to_string=False,
    )

    @staticmethod
    def build_progress(user):
        """根据 9 级规则构造规则列表与用户进度字典。"""
        rules = LEVELS
        current = get_level_by_orders(user.completed_orders)
        current_level = current['level']
        next_rule = None
        for item in rules:
            if item['level'] == current_level + 1:
                next_rule = item
                break
        return {
            'levels': rules,
            'current_level': current_level,
            'current_level_name': current['name'],
            'completed_orders': user.completed_orders,
            'next_level': next_rule['level'] if next_rule else None,
            'next_level_name': next_rule['name'] if next_rule else None,
            'orders_to_next_level': (
                max(0, next_rule['min_orders'] - user.completed_orders)
                if next_rule else None
            ),
            'commission_bonus': current['commission_bonus'],
        }
