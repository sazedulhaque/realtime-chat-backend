"""
Serializers for chat models.
"""

from rest_framework import serializers

from apps.chat.models import Conversation, Participant
from apps.users.serializers import UserSerializer


class ParticipantSerializer(serializers.ModelSerializer):
    """Serializer for conversation participants."""

    user = UserSerializer(read_only=True)
    user_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = Participant
        fields = [
            "id",
            "user",
            "user_id",
            "joined_at",
            "is_active",
            "last_read_at",
        ]
        read_only_fields = ["id", "joined_at", "is_active"]


class AddParticipantSerializer(serializers.Serializer):
    """Serializer for adding a participant to a conversation."""

    user_id = serializers.IntegerField(required=True, help_text="ID of the user to add as a participant")


class RemoveParticipantSerializer(serializers.Serializer):
    """Serializer for removing a participant from a conversation."""

    user_id = serializers.IntegerField(required=True, help_text="ID of the user to remove from the conversation")


class ConversationListSerializer(serializers.ModelSerializer):
    """Serializer for listing conversations."""

    created_by = UserSerializer(read_only=True)
    participant_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            "id",
            "name",
            "created_by",
            "created_at",
            "updated_at",
            "is_active",
            "participant_count",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def get_participant_count(self, obj):
        """Get number of active participants."""
        return obj.participants.filter(is_active=True).count()


class ConversationDetailSerializer(serializers.ModelSerializer):
    """Serializer for conversation details with participants."""

    created_by = UserSerializer(read_only=True)
    participants = ParticipantSerializer(many=True, read_only=True)
    participant_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        help_text="List of user IDs to add as participants",
    )
    message_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            "id",
            "name",
            "created_by",
            "participants",
            "participant_ids",
            "created_at",
            "updated_at",
            "is_active",
            "message_count",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def get_message_count(self, obj):
        """Get total number of messages from Redis."""
        from apps.chat.redis_store import redis_store

        return redis_store.get_message_count(obj.id)

    def create(self, validated_data):
        """Create conversation with participants."""
        participant_ids = validated_data.pop("participant_ids", [])
        request = self.context.get("request")

        # Set created_by to current user
        conversation = Conversation.objects.create(created_by=request.user, **validated_data)

        # Add creator as participant
        Participant.objects.create(conversation=conversation, user=request.user)

        # Add other participants
        from django.contrib.auth import get_user_model

        User = get_user_model()
        for user_id in participant_ids:
            if user_id != request.user.id:  # Don't add creator twice
                try:
                    user = User.objects.get(id=user_id)
                    Participant.objects.create(conversation=conversation, user=user)
                except User.DoesNotExist:
                    pass

        return conversation

    def update(self, instance, validated_data):
        """Update conversation and manage participants."""
        participant_ids = validated_data.pop("participant_ids", None)

        # Update conversation fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Update participants if provided
        if participant_ids is not None:
            from django.contrib.auth import get_user_model

            User = get_user_model()

            # Get existing participant user IDs
            existing_ids = set(instance.participants.filter(is_active=True).values_list("user_id", flat=True))
            new_ids = set(participant_ids)

            # Add new participants
            to_add = new_ids - existing_ids
            for user_id in to_add:
                try:
                    user = User.objects.get(id=user_id)
                    Participant.objects.get_or_create(conversation=instance, user=user, defaults={"is_active": True})
                except User.DoesNotExist:
                    pass

            # Remove participants (set inactive)
            to_remove = existing_ids - new_ids
            instance.participants.filter(user_id__in=to_remove).update(is_active=False)

        return instance


class RedisMessageSerializer(serializers.Serializer):
    """
    Serializer that reflects the actual Redis message data structure.

    Used for reading/displaying messages from Redis.
    Matches the structure stored in Redis lists.
    """

    id = serializers.CharField(read_only=True, help_text="Unique message ID (format: {conv_id}_{count}_{timestamp})")
    conversation_id = serializers.IntegerField(
        read_only=True, help_text="ID of the conversation this message belongs to"
    )
    user_id = serializers.IntegerField(read_only=True, help_text="ID of the user who sent the message")
    message = serializers.CharField(read_only=True, help_text="Message content")
    timestamp = serializers.CharField(read_only=True, help_text="ISO format timestamp when message was sent")


class SendMessageSerializer(serializers.Serializer):
    """Request Serializer for creating/sending chat messages via REST API"""

    message = serializers.CharField(
        max_length=500,
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        help_text="Message content (max 500 characters)",
    )


class MessageSerializer(serializers.Serializer):
    """
    Serializer for creating/sending chat messages via REST API.

    Used for input validation when sending messages.
    """

    message = serializers.CharField(
        max_length=500,
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        help_text="Message content (max 500 characters)",
    )

    def validate_message(self, value):
        """Validate message content."""
        if not value or not value.strip():
            raise serializers.ValidationError("Message cannot be empty or only whitespace")

        if len(value.strip()) < 1:
            raise serializers.ValidationError("Message must contain at least 1 character")

        return value.strip()
