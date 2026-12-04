"""聊天域序列化器。"""
from rest_framework import serializers

from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    """消息：含发送者简要信息，供气泡区分自己/对方。"""

    sender_name = serializers.CharField(source='sender.username', read_only=True)
    sender_role = serializers.SerializerMethodField()
    mine = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ('id', 'conversation', 'sender', 'sender_name', 'sender_role',
                  'content', 'mine', 'created_at')
        read_only_fields = ('id', 'conversation', 'sender', 'created_at')

    def get_sender_role(self, obj):
        return getattr(obj.sender, 'role', '') or ''

    def get_mine(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        return bool(user and user.pk and obj.sender_id == user.pk)


class ConversationSerializer(serializers.ModelSerializer):
    """会话列表项：对方信息 + 最后消息 + 未读数。"""

    peer_id = serializers.SerializerMethodField()
    peer_name = serializers.SerializerMethodField()
    peer_role = serializers.SerializerMethodField()
    peer_role_label = serializers.SerializerMethodField()
    peer_avatar = serializers.SerializerMethodField()
    peer_level = serializers.SerializerMethodField()
    peer_level_name = serializers.SerializerMethodField()
    unread = serializers.SerializerMethodField()
    last_message_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Conversation
        fields = ('id', 'task', 'peer_id', 'peer_name', 'peer_role', 'peer_role_label',
                  'peer_avatar', 'peer_level', 'peer_level_name',
                  'last_message', 'last_message_at', 'unread')

    def _peer(self, obj):
        request = self.context.get('request')
        return obj.other(request.user) if request and request.user else None

    def get_peer_id(self, obj):
        peer = self._peer(obj)
        return peer.pk if peer else None

    def get_peer_name(self, obj):
        peer = self._peer(obj)
        if not peer:
            return ''
        profile = getattr(peer, 'userprofile', None)
        nickname = getattr(profile, 'nickname', '') if profile else ''
        return nickname or peer.username or ''

    def get_peer_role(self, obj):
        peer = self._peer(obj)
        return getattr(peer, 'role', '') or ''

    def get_peer_role_label(self, obj):
        """角色中文标识：商家 / 官方（管理员）/ 达人。"""
        peer = self._peer(obj)
        role = getattr(peer, 'role', '') or ''
        return {
            'merchant': '商家',
            'admin': '官方',
            'talent': '达人',
        }.get(role, '')

    def get_peer_level(self, obj):
        peer = self._peer(obj)
        return int(getattr(peer, 'level', 1) or 1) if peer else 1

    def get_peer_level_name(self, obj):
        peer = self._peer(obj)
        if not peer:
            return ''
        level = int(getattr(peer, 'level', 1) or 1)
        try:
            from apps.accounts.constants import LEVELS
            for item in LEVELS:
                if int(item.get('level', 0)) == level:
                    return item.get('name', '')
        except (ImportError, AttributeError, TypeError, ValueError):
            pass
        return ''

    def get_peer_avatar(self, obj):
        peer = self._peer(obj)
        if not peer:
            return ''
        profile = getattr(peer, 'profile', None) or getattr(peer, 'userprofile', None)
        if profile is None:
            return ''
        if getattr(profile, 'avatar_data', None):
            return f'/api/v1/accounts/avatars/{peer.pk}'
        return getattr(profile, 'avatar', '') or ''

    def get_unread(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if not user or not user.pk:
            return 0
        # 未读判定按用户所在侧的字段
        if obj.user_a_id == user.pk:
            qs = obj.messages.filter(read_by_a=False).exclude(sender_id=user.pk)
        elif obj.user_b_id == user.pk:
            qs = obj.messages.filter(read_by_b=False).exclude(sender_id=user.pk)
        return qs.count()
