"""
Views for chat API endpoints.
"""

import logging

from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.chat.models import Conversation, Participant
from apps.chat.redis_store import redis_store
from apps.chat.serializers import (
    AddParticipantSerializer,
    ConversationDetailSerializer,
    ConversationListSerializer,
    MessageSerializer,
    ParticipantSerializer,
    RedisMessageSerializer,
    RemoveParticipantSerializer,
    SendMessageSerializer,
)

logger = logging.getLogger(__name__)


class ConversationViewSet(viewsets.ModelViewSet):
    """
    API endpoint for conversations.

    list: Get all conversations for current user
    retrieve: Get details of a specific conversation
    create: Create a new conversation
    update: Update conversation (creator only)
    partial_update: Partially update conversation (creator only)
    destroy: Deactivate conversation (creator only)
    """

    permission_classes = [IsAuthenticated]
    filterset_fields = ["is_active"]
    search_fields = ["name"]
    ordering_fields = ["created_at", "updated_at"]
    ordering = ["-updated_at"]

    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == "list":
            return ConversationListSerializer
        return ConversationDetailSerializer

    def get_queryset(self):
        """
        Return conversations that the user is a participant in.

        Users can only see conversations they're part of.
        """
        user = self.request.user

        # Get conversations where user is a participant
        participant_conversation_ids = Participant.objects.filter(user=user, is_active=True).values_list(
            "conversation_id", flat=True
        )

        # Return conversations where user is either creator or participant
        return (
            Conversation.objects.filter(
                Q(id__in=participant_conversation_ids) | Q(created_by=user),
                is_active=True,
            )
            .distinct()
            .select_related("created_by")
            .prefetch_related("participants__user")
        )

    def perform_destroy(self, instance):
        """Soft delete: set is_active to False instead of actual deletion."""
        instance.is_active = False
        instance.save()
        logger.info(f"Conversation {instance.id} deactivated by user {self.request.user.id}")

    @action(detail=True, methods=["get"])
    def messages(self, request, pk=None):
        """
        Get all messages for a conversation from Redis.

        GET /api/conversations/{id}/messages/
        """
        conversation = self.get_object()

        # Check if user has access
        if not self.request.user or not request.user.is_authenticated:
            return Response(
                {"detail": "Authentication required"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Verify user is a participant
        is_participant = Participant.objects.filter(
            conversation=conversation, user=request.user, is_active=True
        ).exists()

        if not is_participant and conversation.created_by != request.user:
            return Response(
                {"detail": "You are not a participant in this conversation"},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Get messages from Redis
        try:
            messages = redis_store.get_all_messages(conversation.id)

            # Serialize the messages using RedisMessageSerializer
            serialized_messages = RedisMessageSerializer(messages, many=True).data

            return Response(
                {
                    "conversation_id": conversation.id,
                    "messages": serialized_messages,
                    "count": len(messages),
                }
            )
        except Exception as e:
            logger.error(f"Error retrieving messages: {e}", exc_info=True)
            return Response(
                {"detail": "Error retrieving messages"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @extend_schema(request=AddParticipantSerializer)
    @action(
        detail=True,
        methods=["post"],
        serializer_class=AddParticipantSerializer,
    )
    def add_participant(self, request, pk=None):
        """
        Add a participant to the conversation.

        POST /api/conversations/{id}/add_participant/
        Body: {"user_id": 123}
        """
        conversation = self.get_object()

        # Only creator can add participants
        if conversation.created_by != request.user:
            return Response(
                {"detail": "Only the conversation creator can add participants"},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Validate request data
        serializer = AddParticipantSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user_id = serializer.validated_data["user_id"]

        # Check if user exists
        from django.contrib.auth import get_user_model

        User = get_user_model()
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)

        # Add or reactivate participant
        participant, created = Participant.objects.get_or_create(conversation=conversation, user=user)

        if not created and not participant.is_active:
            participant.is_active = True
            participant.save()

        serializer = ParticipantSerializer(participant)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(request=RemoveParticipantSerializer)
    @action(
        detail=True,
        methods=["post"],
        serializer_class=RemoveParticipantSerializer,
    )
    def remove_participant(self, request, pk=None):
        """
        Remove a participant from the conversation.

        POST /api/conversations/{id}/remove_participant/
        Body: {"user_id": 123}
        """
        conversation = self.get_object()

        # Only creator can remove participants
        if conversation.created_by != request.user:
            return Response(
                {"detail": "Only the conversation creator can remove participants"},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Validate request data
        serializer = RemoveParticipantSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user_id = serializer.validated_data["user_id"]

        # Cannot remove creator
        if user_id == conversation.created_by.id:
            return Response(
                {"detail": "Cannot remove conversation creator"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Deactivate participant
        try:
            participant = Participant.objects.get(conversation=conversation, user_id=user_id)
            participant.is_active = False
            participant.save()
            return Response({"detail": "Participant removed successfully"})
        except Participant.DoesNotExist:
            return Response({"detail": "Participant not found"}, status=status.HTTP_404_NOT_FOUND)

    @extend_schema(request=SendMessageSerializer)
    @action(detail=True, methods=["post"], serializer_class=MessageSerializer)
    def send_message(self, request, pk=None):
        """
        Send a message to the conversation via REST API.

        POST /api/chat/conversations/{id}/send_message/
        Body: {
            "message": "Hello world"
        }

        This is an alternative to WebSocket messaging for non-real-time use cases.
        """
        conversation = self.get_object()

        # Verify user is a participant
        is_participant = Participant.objects.filter(
            conversation=conversation, user=request.user, is_active=True
        ).exists()

        if not is_participant and conversation.created_by != request.user:
            logger.warning(
                f"User {request.user.id} attempted to send message to "
                f"conversation {conversation.id} without permission"
            )
            return Response(
                {"detail": "You are not a participant in this conversation"},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Validate input
        serializer = MessageSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning(f"Invalid message data from user {request.user.id}: " f"{serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Save message to Redis
            message_data = redis_store.save_message(
                conversation_id=conversation.id,
                user_id=request.user.id,
                message=serializer.validated_data["message"],
            )

            # TODO: Broadcast to WebSocket group if needed
            # This would require using channel layers from REST view

            logger.info(
                f"Message sent via REST API: conversation={conversation.id}, "
                f"user={request.user.id}, msg_id={message_data['id']}"
            )

            # Serialize the message using RedisMessageSerializer
            serialized_message = RedisMessageSerializer(message_data).data

            return Response(
                {
                    "detail": "Message sent successfully",
                    "message": serialized_message,
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as e:
            logger.error(f"Error sending message via REST API: {e}", exc_info=True)
            return Response(
                {"detail": "Error sending message"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
