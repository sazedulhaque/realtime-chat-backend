"""
Chat models for storing conversations and participants.

Conversations are stored in PostgreSQL for persistence.
Messages are stored in Redis for real-time performance.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


class Conversation(BaseModel):
    """
    Represents a chat conversation.

    Only accessible to explicitly added participants.
    """

    name = models.CharField(
        _("conversation name"),
        max_length=255,
        help_text=_("Display name for the conversation"),
    )
    users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="Participant",
        related_name="conversations",
        verbose_name=_("participants"),
        help_text=_("Users who can access this conversation"),
    )
    is_active = models.BooleanField(
        _("is active"),
        default=True,
        help_text=_("Whether this conversation is active"),
    )

    class Meta:
        verbose_name = _("conversation")
        verbose_name_plural = _("conversations")
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["-updated_at"]),
            models.Index(fields=["created_by", "-created_at"]),
        ]

    def __str__(self):
        return self.name

    def get_redis_key(self):
        """Get Redis key for storing messages of this conversation."""
        return f"chat:conversation:{self.id}:messages"

    def get_channel_name(self):
        """Get channel group name for WebSocket broadcasting."""
        return f"chat_{self.id}"


class Participant(models.Model):
    """
    Through model for Conversation-User many-to-many relationship.

    Stores additional data about a user's participation in a conversation.
    """

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="participants",
        verbose_name=_("conversation"),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="participations",
        verbose_name=_("user"),
    )
    joined_at = models.DateTimeField(
        _("joined at"),
        auto_now_add=True,
        db_index=True,
        help_text=_("When the user joined the conversation"),
    )
    is_active = models.BooleanField(
        _("is active"),
        default=True,
        help_text=_("Whether this participant is still active in the conversation"),
    )
    last_read_at = models.DateTimeField(
        _("last read at"),
        null=True,
        blank=True,
        help_text=_("Timestamp when user last read messages"),
    )

    class Meta:
        verbose_name = _("participant")
        verbose_name_plural = _("participants")
        ordering = ["joined_at"]
        unique_together = [["conversation", "user"]]
        indexes = [
            models.Index(fields=["conversation", "user"]),
            models.Index(fields=["user", "-joined_at"]),
        ]

    def __str__(self):
        return f"{self.user.email} in {self.conversation.name}"
