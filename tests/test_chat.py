"""
Test cases for chat module.

Tests cover:
- Conversation model functionality
- Redis message storage and retrieval
- REST API endpoints for chat
"""

import pytest
from django.contrib.auth import get_user_model
from rest_framework import status

from apps.chat.models import Conversation, Participant
from apps.chat.redis_store import redis_store

User = get_user_model()


@pytest.mark.chat
class TestConversationModel:
    """Test Conversation model functionality."""

    def test_create_conversation(self, user1):
        """Test creating a conversation."""
        conversation = Conversation.objects.create(name="Test Chat", created_by=user1)

        assert conversation.name == "Test Chat"
        assert conversation.created_by == user1
        assert conversation.is_active is True

    def test_add_participants(self, conversation, user1, user2):
        """Test adding participants to conversation."""
        Participant.objects.create(conversation=conversation, user=user1)
        Participant.objects.create(conversation=conversation, user=user2)

        assert conversation.participants.count() == 2
        assert user1 in conversation.users.all()
        assert user2 in conversation.users.all()


@pytest.mark.chat
class TestRedisMessageStorage:
    """Test Redis message storage operations."""

    def test_save_and_retrieve_message(self, conversation, user1):
        """Test saving and retrieving messages."""
        # Save message
        message = redis_store.save_message(conversation_id=conversation.id, user_id=user1.id, message="Hello World!")

        assert "id" in message
        assert message["message"] == "Hello World!"
        assert message["user_id"] == user1.id

        # Retrieve messages
        messages = redis_store.get_all_messages(conversation.id)
        assert len(messages) == 1
        assert messages[0]["message"] == "Hello World!"

    def test_message_count(self, conversation, user1):
        """Test message count."""
        # Initially 0
        count = redis_store.get_message_count(conversation.id)
        assert count == 0

        # Add 3 messages
        for i in range(3):
            redis_store.save_message(conversation_id=conversation.id, user_id=user1.id, message=f"Message {i+1}")

        count = redis_store.get_message_count(conversation.id)
        assert count == 3


@pytest.mark.chat
@pytest.mark.api
class TestConversationAPI:
    """Test Conversation REST API endpoints."""

    def test_create_conversation(self, authenticated_chat_client, user2):
        """Test creating conversation via API."""
        response = authenticated_chat_client.post(
            "/api/chat/conversations/", {"name": "API Test Chat", "participant_ids": [user2.id]}
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["name"] == "API Test Chat"

        # Verify participants
        conversation_id = response.data["id"]
        conversation = Conversation.objects.get(id=conversation_id)
        assert conversation.participants.count() == 2

    def test_list_conversations(self, authenticated_chat_client, conversation):
        """Test listing conversations via API."""
        # Add authenticated user as participant
        Participant.objects.create(conversation=conversation, user=authenticated_chat_client.user)

        response = authenticated_chat_client.get("/api/chat/conversations/")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] >= 1

    def test_send_message(self, authenticated_chat_client, conversation, user2):
        """Test sending messages between two users via API."""
        # Add both users as participants
        Participant.objects.create(conversation=conversation, user=authenticated_chat_client.user)
        Participant.objects.create(conversation=conversation, user=user2)

        # User1 sends first message
        response = authenticated_chat_client.post(
            f"/api/chat/conversations/{conversation.id}/send_message/", {"message": "Hello from user1"}
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["message"]["message"] == "Hello from user1"
        assert response.data["message"]["user_id"] == authenticated_chat_client.user.id

        # Simulate user2 sending a reply (save directly to Redis for this test)
        redis_store.save_message(conversation_id=conversation.id, user_id=user2.id, message="Hi back from user2")

        # Verify both messages in Redis
        messages = redis_store.get_all_messages(conversation.id)
        assert len(messages) == 2
        assert messages[0]["message"] == "Hello from user1"
        assert messages[0]["user_id"] == authenticated_chat_client.user.id
        assert messages[1]["message"] == "Hi back from user2"
        assert messages[1]["user_id"] == user2.id
