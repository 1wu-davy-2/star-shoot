"""聊天域 API：会话列表 / 发起会话 / 消息收发 / 已读标记 / 未读数。

统一响应 {code, message, data}；会话仅参与者可访问。
消息收发在事务外、失败不影响读取；未读数按用户所在侧字段统计。
"""
from django.db import transaction
from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.exceptions import BizError
from common.responses import error, success

from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer


def _get_conversation_for_user(pk, user):
    conv = Conversation.objects.select_related('user_a', 'user_b', 'task').filter(pk=pk).first()
    if conv is None:
        raise BizError('会话不存在', code='CONVERSATION_NOT_FOUND', status=404)
    if user.pk not in (conv.user_a_id, conv.user_b_id):
        raise BizError('无权访问该会话', code='FORBIDDEN', status=403)
    return conv


class ConversationListView(APIView):
    """GET /conversations  我的会话列表；POST /conversations  发起（获取）会话。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = (Conversation.objects
              .filter(Q(user_a=request.user) | Q(user_b=request.user))
              .select_related('user_a', 'user_b', 'task')
              .order_by('-last_message_at', '-updated_at'))
        data = ConversationSerializer(qs, many=True, context={'request': request}).data
        return success(data=data)

    def post(self, request):
        peer_id = request.data.get('peer_id')
        task_id = request.data.get('task_id')
        if not peer_id:
            raise BizError('缺少对方用户 ID', code='PEER_REQUIRED', status=400)
        from django.contrib.auth import get_user_model
        User = get_user_model()
        peer = User.objects.filter(pk=peer_id).first()
        if peer is None:
            raise BizError('对方用户不存在', code='PEER_NOT_FOUND', status=404)
        if peer.pk == request.user.pk:
            raise BizError('不能与自己创建会话', code='SELF_CONVERSATION', status=400)

        task = None
        if task_id:
            from apps.tasks.models import Task
            task = Task.objects.filter(pk=task_id).first()

        a, b = Conversation.ordered_pair(request.user, peer)
        with transaction.atomic():
            conv, _created = Conversation.objects.select_for_update().get_or_create(
                user_a=a, user_b=b, task=task,
                defaults={'last_message': ''},
            )
        return success(
            data=ConversationSerializer(conv, context={'request': request}).data,
            message='会话已就绪',
        )


class MessageListView(APIView):
    """GET /conversations/{id}/messages  消息列表（正序，支持 ?after_id 增量）。"""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        conv = _get_conversation_for_user(pk, request.user)
        qs = conv.messages.select_related('sender').all()
        after_id = request.query_params.get('after_id')
        if after_id and str(after_id).isdigit():
            qs = qs.filter(id__gt=int(after_id))
        data = MessageSerializer(qs, many=True, context={'request': request}).data
        return success(data=data)


class MessageSendView(APIView):
    """POST /conversations/{id}/messages  发送消息。"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        conv = _get_conversation_for_user(pk, request.user)
        content = (request.data.get('content') or '').strip()
        if not content:
            raise BizError('消息内容不能为空', code='EMPTY_MESSAGE', status=400)
        if len(content) > 2000:
            raise BizError('消息过长（最多 2000 字）', code='MESSAGE_TOO_LONG', status=400)

        msg = Message.objects.create(
            conversation=conv, sender=request.user, content=content,
            read_by_a=(conv.user_a_id == request.user.pk),
            read_by_b=(conv.user_b_id == request.user.pk),
        )
        conv.last_message = content[:255]
        conv.last_message_at = msg.created_at
        conv.save(update_fields=['last_message', 'last_message_at', 'updated_at'])
        return success(
            data=MessageSerializer(msg, context={'request': request}).data,
            message='已发送',
        )


class ConversationReadView(APIView):
    """POST /conversations/{id}/read  将对方发来的消息标记为已读。"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        conv = _get_conversation_for_user(pk, request.user)
        # 只把我所在那一侧尚未读、且由对方发出的消息标记为已读
        field = 'read_by_a' if conv.user_a_id == request.user.pk else 'read_by_b'
        conv.messages.exclude(sender_id=request.user.pk).filter(
            **{field: False},
        ).update(**{field: True})
        return success(data={'read': True})


class UnreadCountView(APIView):
    """GET /unread-count  我在所有会话中的未读消息总数。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        convs = Conversation.objects.filter(
            Q(user_a=user) | Q(user_b=user),
        ).select_related('user_a', 'user_b')
        total = 0
        for conv in convs:
            side = 'read_by_a' if conv.user_a_id == user.pk else 'read_by_b'
            total += conv.messages.filter(**{side: False}).exclude(
                sender_id=user.pk).count()
        return success(data={'unread': total})
