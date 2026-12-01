"""聊天域路由，挂载于 /api/v1/chat/。"""
from django.urls import path

from . import views

app_name = 'chat'

urlpatterns = [
    path('conversations', views.ConversationListView.as_view(), name='conversation-list'),
    path('conversations/<int:pk>/messages', views.MessageListView.as_view(), name='message-list'),
    path('conversations/<int:pk>/messages/send', views.MessageSendView.as_view(), name='message-send'),
    path('conversations/<int:pk>/read', views.ConversationReadView.as_view(), name='conversation-read'),
    path('unread-count', views.UnreadCountView.as_view(), name='unread-count'),
]
