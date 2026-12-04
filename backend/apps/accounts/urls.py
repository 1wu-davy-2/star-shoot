"""用户域路由。

由 config/urls.py 以 include('apps.accounts.urls') 挂载，
实际完整路径以 config 中的统一前缀（如 /api/v1/）为准。
"""

from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('auth/register', views.RegisterView.as_view(), name='register'),
    path('auth/login', views.LoginView.as_view(), name='login'),
    path('auth/sms/send', views.SendSmsCodeView.as_view(), name='sms-send'),
    path('auth/email/send', views.SendEmailCodeView.as_view(), name='email-send'),
    path('auth/refresh', views.RefreshView.as_view(), name='refresh'),
    path('me', views.MeView.as_view(), name='me'),
    path('me/profile', views.MyProfileView.as_view(), name='me-profile'),
    path('me/photos', views.MyPhotosView.as_view(), name='me-photos'),
    path('me/photos/<int:pk>', views.MyPhotoDeleteView.as_view(),
         name='me-photo-detail'),
    path('me/avatar', views.MyAvatarView.as_view(), name='me-avatar'),
    path('me/address', views.MyAddressView.as_view(), name='me-address'),
    path('me/readiness', views.ReadinessView.as_view(), name='me-readiness'),
    path('photos/<int:pk>', views.TalentPhotoView.as_view(), name='talent-photo'),
    path('avatars/<int:user_id>', views.AvatarView.as_view(), name='avatar'),
    path('users/<int:user_id>', views.PublicUserView.as_view(), name='public-user'),
    path('me/alipay', views.AlipayView.as_view(), name='alipay'),
    path('levels', views.LevelsView.as_view(), name='levels'),
]
