"""
Redis utilities for chat message storage.

Messages are stored in Redis for fast access and real-time performance.
Each conversation has its own Redis list for chronological message storage.
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

import redis
from django.conf import settings

logger = logging.getLogger(__name__)


class RedisMessageStore:
    """
    Singleton class for managing chat messages in Redis.

    Uses Redis Lists for chronological message storage per conversation.
    Key format: chat:conversation:{id}:messages

    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(RedisMessageStore, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """Initialize Redis connection."""
        redis_host = settings.CHANNEL_LAYERS["default"]["CONFIG"]["hosts"][0][0]
        redis_port = settings.CHANNEL_LAYERS["default"]["CONFIG"]["hosts"][0][1]

        self.redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=1,  # Use DB 1 for messages (DB 0 is for Channels)
            decode_responses=True,  # Automatically decode bytes to strings
        )

    def _get_message_key(self, conversation_id: int) -> str:
        """Get Redis key for conversation messages."""
        return f"chat:conversation:{conversation_id}:messages"

    def _generate_message_id(self, conversation_id: int) -> str:
        """
        Generate a unique message ID.

        Format: {conversation_id}_{count}_{timestamp}
        """
        count = self.redis_client.llen(self._get_message_key(conversation_id))
        timestamp = int(datetime.now(timezone.utc).timestamp() * 1000)
        return f"{conversation_id}_{count + 1}_{timestamp}"

    def save_message(
        self,
        conversation_id: int,
        user_id: int,
        message: str,
    ) -> Dict[str, Any]:
        """
        Save a message to Redis.

        Args:
            conversation_id: ID of the conversation
            user_id: ID of the user sending the message
            message: Message content

        Returns:
            Dict containing the saved message data
        """
        timestamp = datetime.now(timezone.utc).isoformat()

        message_data = {
            "id": self._generate_message_id(conversation_id),
            "conversation_id": conversation_id,
            "user_id": user_id,
            "message": message,
            "timestamp": timestamp,
        }

        try:
            key = self._get_message_key(conversation_id)
            # Store as JSON string in Redis list
            self.redis_client.rpush(key, json.dumps(message_data))

            logger.debug(
                f"Message saved to Redis: conversation={conversation_id}, "
                f"user={user_id}, msg_id={message_data['id']}"
            )

            return message_data

        except Exception as e:
            logger.error(f"Error saving message to Redis: {e}", exc_info=True)
            raise

    def get_messages(
        self,
        conversation_id: int,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve messages from Redis for a conversation.

        Args:
            conversation_id: ID of the conversation
            limit: Maximum number of messages to retrieve
            offset: Offset from the end (0 = most recent)

        Returns:
            List of message dictionaries
        """
        try:
            key = self._get_message_key(conversation_id)
            total = self.redis_client.llen(key)

            if total == 0:
                return []

            start = -(limit + offset) if (limit + offset) <= total else 0
            end = -1 - offset if offset > 0 else -1

            # Get messages from Redis list
            messages_json = self.redis_client.lrange(key, start, end)
            messages = [json.loads(msg) for msg in messages_json]

            logger.debug(f"Retrieved {len(messages)} messages for conversation {conversation_id}")

            return messages

        except Exception as e:
            logger.error(f"Error retrieving messages from Redis: {e}", exc_info=True)
            return []

    def get_all_messages(self, conversation_id: int) -> List[Dict[str, Any]]:
        """
        Retrieve all messages for a conversation.

        Args:
            conversation_id: ID of the conversation

        Returns:
            List of all message dictionaries
        """
        try:
            key = self._get_message_key(conversation_id)
            messages_json = self.redis_client.lrange(key, 0, -1)
            messages = [json.loads(msg) for msg in messages_json]

            logger.debug(f"Retrieved all {len(messages)} messages for conversation {conversation_id}")

            return messages

        except Exception as e:
            logger.error(f"Error retrieving all messages from Redis: {e}", exc_info=True)
            return []

    def get_message_count(self, conversation_id: int) -> int:
        """
        Get the total number of messages in a conversation.

        Args:
            conversation_id: ID of the conversation

        Returns:
            Number of messages
        """
        try:
            key = self._get_message_key(conversation_id)
            return self.redis_client.llen(key)
        except Exception as e:
            logger.error(f"Error getting message count from Redis: {e}", exc_info=True)
            return 0

    def delete_messages(self, conversation_id: int) -> bool:
        """
        Delete all messages for a conversation.

        Args:
            conversation_id: The conversation ID

        Returns:
            True if deleted, False otherwise
        """
        key = f"chat:conversation:{conversation_id}:messages"
        return self.redis_client.delete(key) > 0


# Singleton instance
redis_store = RedisMessageStore()
