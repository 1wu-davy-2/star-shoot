"""聊天域模型：一对一沟通会话与消息。

设计说明：
- 会话双方规范化存储（user_a_id < user_b_id），保证 (a, b, task) 组合唯一，
  同一对用户针对同一任务重复「发起会话」不会产生多条会话；
- task 可空：支持不绑定任务的通用沟通（如管理员与达人）；
- 未读判定：Message.read_by_a / read_by_b 分别记录两侧是否已读，
  发送方的消息对自己的未读数恒为 0。
"""
from django.conf import settings
from django.db import models

from common.models import TimeStampedModel


class Conversation(TimeStampedModel):
    """一对一沟通会话，可关联到某个任务上下文。"""

    user_a = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversations_as_a',
        verbose_name='参与者A（id 较小一侧）',
    )
    user_b = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversations_as_b',
        verbose_name='参与者B',
    )
    task = models.ForeignKey(
        'tasks.Task', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='conversations', verbose_name='关联任务',
    )
    last_message = models.CharField('最后一条消息摘要', max_length=255, blank=True, default='')
    last_message_at = models.DateTimeField('最后消息时间', null=True, blank=True, db_index=True)

    class Meta:
        verbose_name = '会话'
        verbose_name_plural = '会话'
        constraints = [
            models.UniqueConstraint(
                fields=['user_a', 'user_b', 'task'], name='uniq_conv_a_b_task',
            ),
        ]
        indexes = [
            models.Index(fields=['user_a', 'last_message_at'], name='conv_a_last_idx'),
            models.Index(fields=['user_b', 'last_message_at'], name='conv_b_last_idx'),
        ]

    def __str__(self):
        return f'Conversation<{self.pk} {self.user_a_id}-{self.user_b_id}>'

    def other(self, user):
        """返回 user 的对话另一方。"""
        return self.user_b if self.user_a_id == user.pk else self.user_a

    @staticmethod
    def ordered_pair(user_x, user_y):
        """按 id 排序返回 (a, b)，保证会话唯一性。"""
        if user_x.pk <= user_y.pk:
            return user_x, user_y
        return user_y, user_x


class Message(models.Model):
    """会话内的单条消息。"""

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name='messages',
        verbose_name='会话',
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE, related_name='chat_messages',
        verbose_name='发送者',
    )
    content = models.TextField('内容', max_length=2000)
    read_by_a = models.BooleanField('A 侧已读', default=False, db_index=True)
    read_by_b = models.BooleanField('B 侧已读', default=False, db_index=True)
    created_at = models.DateTimeField('发送时间', auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = '聊天消息'
        verbose_name_plural = '聊天消息'
        ordering = ('created_at', 'id')
        indexes = [
            models.Index(fields=['conversation', 'created_at'], name='msg_conv_time_idx'),
        ]

    def __str__(self):
        return f'Message<{self.pk} conv={self.conversation_id}>'

    def is_read_by(self, user):
        return self.read_by_a if self.conversation.user_a_id == user.pk else self.read_by_b
