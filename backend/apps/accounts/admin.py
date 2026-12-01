from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import AlipayAccount, User, UserLevelSnapshot, UserProfile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('id', 'phone', 'role', 'level', 'completed_orders',
                    'credit_score', 'status', 'is_staff')
    list_filter = ('role', 'level', 'status', 'is_staff')
    search_fields = ('phone', 'username')
    ordering = ('-id',)
    # 手机号作为主标识字段，加入字段集以兼容 Django 原生用户管理表单。
    fieldsets = BaseUserAdmin.fieldsets + (
        ('星拍业务字段', {
            'fields': ('phone', 'role', 'level', 'completed_orders',
                       'credit_score', 'status'),
        }),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('星拍业务字段', {
            'fields': ('phone', 'role'),
        }),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'nickname', 'gender', 'city', 'follower_count')
    search_fields = ('nickname', 'user__phone')
    raw_id_fields = ('user',)


@admin.register(AlipayAccount)
class AlipayAccountAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'real_name', 'status', 'verified_at')
    list_filter = ('status',)
    search_fields = ('real_name', 'alipay_account', 'user__phone')
    raw_id_fields = ('user',)


@admin.register(UserLevelSnapshot)
class UserLevelSnapshotAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'level', 'reached_at')
    list_filter = ('level',)
    search_fields = ('user__phone',)
    raw_id_fields = ('user',)
    ordering = ('-reached_at',)
