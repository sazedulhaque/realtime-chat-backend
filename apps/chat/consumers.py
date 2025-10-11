"""
WebSocket consumer for real-time chat functionality.

Handles:
- WebSocket connections and disconnections
- Real-time message sending and receiving
- Broadcasting messages to all participants in a conversation
- Loading historical messages from Redis on connection
"""

import json
import logging
from typing import Any, Dict

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth import get_user_model

from apps.chat.models import Conversation, Participant
from apps.chat.redis_store import redis_store

logger = logging.getLogger(__name__)

User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for chat functionality.

    URL: ws://localhost:8000/ws/chat/{conversation_id}/
    """

    async def connect(self):
        """
        Handle WebSocket connection.

        - Authenticate user
        - Verify user has access to conversation
        - Join conversation channel group
        - Send historical messages
        """
        self.user = self.scope["user"]
        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]

        # Converting the conversation id into a group name by adding a chat_string
        self.conversation_group_name = f"chat_{self.conversation_id}"

        # Check if user is authenticated
        if not self.user or not self.user.is_authenticated:
            logger.warning(f"Unauthenticated connection attempt for conversation {self.conversation_id}")
            await self.close(code=4001)
            return

        # Verify user has access to this conversation
        has_access = await self.check_user_access()
        if not has_access:
            logger.warning(f"User {self.user.id} denied access to conversation {self.conversation_id}")
            await self.close(code=4003)
            return

        # Accept the WebSocket connection
        await self.accept()

        # Join conversation group
        await self.channel_layer.group_add(
            # The chat room name
            self.conversation_group_name,
            # unique identifier connection ID (automatically created per connection)
            self.channel_name,
        )

        logger.info(f"User {self.user.id} connected to conversation {self.conversation_id}")

        # Send historical messages from Redis
        await self.send_historical_messages()

        # Send connection confirmation
        await self.send(
            text_data=json.dumps(
                {
                    "type": "connection_established",
                    "message": "Connected to chat",
                    "conversation_id": self.conversation_id,
                    "user_id": self.user.id,
                }
            )
        )

    async def disconnect(self, close_code):
        """
        Handle WebSocket disconnection.

        - Leave conversation group
        """
        logger.info(
            f"User {self.user.id if self.user else 'Unknown'} "
            f"disconnected from conversation {self.conversation_id} "
            f"(code: {close_code})"
        )

        # Leave conversation group
        if hasattr(self, "conversation_group_name"):
            await self.channel_layer.group_discard(
                self.conversation_group_name,
                self.channel_name,
            )

    async def receive(self, text_data):
        """
        Handle incoming WebSocket message from client.

        Expected format:
        {
            "type": "chat_message",
            "message": "Hello world"
        }
        """
        try:
            data = json.loads(text_data)
            message_type = data.get("type", "chat_message")

            if message_type == "chat_message":
                await self.handle_chat_message(data)
            else:
                logger.warning(f"Unknown message type: {message_type}")

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON received: {e}")
            await self.send(text_data=json.dumps({"type": "error", "message": "Invalid message format"}))
        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            await self.send(text_data=json.dumps({"type": "error", "message": "Error processing message"}))

    async def handle_chat_message(self, data: Dict[str, Any]):
        """
        Handle incoming chat message.

        - Save message to Redis
        - Broadcast to all participants in conversation
        """
        message = data.get("message", "").strip()

        if not message:
            await self.send(text_data=json.dumps({"type": "error", "message": "Message cannot be empty"}))
            return

        # Save message to Redis (synchronous call in async context)
        message_data = await database_sync_to_async(redis_store.save_message)(
            conversation_id=int(self.conversation_id),
            user_id=self.user.id,
            message=message,
        )

        # Broadcast message to conversation group
        await self.channel_layer.group_send(
            self.conversation_group_name,
            {
                "type": "message_broadcast_handler",
                "message_data": message_data,
            },
        )

        logger.debug(f"Message from user {self.user.id} broadcasted to conversation {self.conversation_id}")

    async def message_broadcast_handler(self, event):
        """
        Receive message from conversation group and send to WebSocket.

        This is called when a message is broadcast to the group.
        """
        message_data = event["message_data"]

        # Send message to WebSocket
        await self.send(
            text_data=json.dumps(
                {
                    "type": "chat_message",
                    "data": message_data,
                }
            )
        )

    async def send_historical_messages(self):
        """
        Load and send all historical messages from Redis.

        Called when user connects to conversation.
        """
        try:
            # Get all messages from Redis (synchronous call in async context)
            messages = await database_sync_to_async(redis_store.get_all_messages)(int(self.conversation_id))

            # Send messages to client
            await self.send(
                text_data=json.dumps(
                    {
                        "type": "message_history",
                        "messages": messages,
                        "count": len(messages),
                    }
                )
            )

            logger.info(
                f"Sent {len(messages)} historical messages to user {self.user.id} "
                f"for conversation {self.conversation_id}"
            )

        except Exception as e:
            logger.error(f"Error sending historical messages: {e}", exc_info=True)
            await self.send(
                text_data=json.dumps(
                    {
                        "type": "error",
                        "message": "Error loading message history",
                    }
                )
            )

    @database_sync_to_async
    def check_user_access(self) -> bool:
        """
        Check if user has access to this conversation.

        User must be a participant in the conversation.
        """
        try:
            conversation = Conversation.objects.get(id=self.conversation_id, is_active=True)

            # User must be an active participant
            return Participant.objects.filter(conversation=conversation, user=self.user, is_active=True).exists()

        except Conversation.DoesNotExist:
            logger.warning(f"Conversation {self.conversation_id} does not exist")
            return False
