"""
WebSocket authentication middleware for JWT tokens.
"""

import logging
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken

logger = logging.getLogger(__name__)
User = get_user_model()


class JWTAuthMiddleware(BaseMiddleware):
    """
    Custom middleware to authenticate WebSocket connections using JWT tokens.

    Expects token in query string: ws://localhost:8000/ws/chat/1/?token=YOUR_JWT_TOKEN
    """

    async def __call__(self, scope, receive, send):
        """Authenticate the WebSocket connection."""
        # Get token from query string
        query_string = scope.get("query_string", b"").decode()
        query_params = parse_qs(query_string)
        token = query_params.get("token", [None])[0]

        # Authenticate user
        if token:
            try:
                # Validate JWT token
                access_token = AccessToken(token)
                user_id = access_token["user_id"]

                # Get user from database
                scope["user"] = await self.get_user(user_id)
                logger.info(f"WebSocket authenticated user {user_id}")
            except Exception as e:
                logger.warning(f"WebSocket authentication failed: {e}")
                scope["user"] = AnonymousUser()
        else:
            logger.warning("No token provided in WebSocket connection")
            scope["user"] = AnonymousUser()

        return await super().__call__(scope, receive, send)

    @database_sync_to_async
    def get_user(self, user_id):
        """Get user from database."""
        try:
            return User.objects.get(id=user_id)
        except User.DoesNotExist:
            return AnonymousUser()
