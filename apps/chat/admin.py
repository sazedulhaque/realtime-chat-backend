"""
Admin configuration for chat models.
"""

from django.contrib import admin

from apps.chat.models import Conversation, Participant
from apps.users.admin import BaseModelAdmin


class ParticipantInline(admin.TabularInline):
    """Inline admin for participants."""

    model = Participant
    extra = 1
    fields = ["user", "is_active", "joined_at", "last_read_at"]
    readonly_fields = ["joined_at"]
    autocomplete_fields = ["user"]


@admin.register(Conversation)
class ConversationAdmin(BaseModelAdmin):
    """Admin for conversations."""

    list_display = [
        "id",
        "name",
        "created_by",
        "is_active",
        "created_at",
        "updated_at",
    ]
    list_filter = ["is_active", "created_at"]
    search_fields = ["name", "created_by__email"]
    readonly_fields = ["created_at", "updated_at"]
    autocomplete_fields = ["created_by"]
    inlines = [ParticipantInline]


@admin.register(Participant)
class ParticipantAdmin(BaseModelAdmin):
    """Admin for participants."""

    list_display = [
        "id",
        "conversation",
        "user",
        "is_active",
        "joined_at",
        "last_read_at",
    ]
    list_filter = ["is_active", "joined_at"]
    search_fields = ["conversation__name", "user__email"]
    readonly_fields = ["joined_at"]
    autocomplete_fields = ["conversation", "user"]
    date_hierarchy = "joined_at"
