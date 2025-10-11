"""
Pytest configuration and fixtures for the entire test suite.
"""

import pytest
from django.contrib.auth import get_user_model
from model_bakery import baker
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


@pytest.fixture
def api_client():
    """Return an unauthenticated API client."""
    return APIClient()


@pytest.fixture
def user(db):
    """Create a regular user."""
    return baker.make(
        User,
        email="testuser@example.com",
        first_name="Test",
        last_name="User",
        is_active=True,
        is_staff=False,
        is_superuser=False,
    )


@pytest.fixture
def admin_user(db):
    """Create an admin user."""
    return baker.make(
        User,
        email="admin@example.com",
        first_name="Admin",
        last_name="User",
        is_active=True,
        is_staff=True,
        is_superuser=True,
    )


@pytest.fixture
def user_with_password(db):
    """Create a user with a known password."""
    user = User.objects.create_user(
        email="user@example.com",
        password="testpass123",
        first_name="Test",
        last_name="User",
    )
    user.raw_password = "testpass123"  # Store for tests
    return user


@pytest.fixture
def user1(db):
    """Create first user for chat/multi-user tests."""
    return User.objects.create_user(email="user1@test.com", password="testpass123", first_name="User", last_name="One")


@pytest.fixture
def user2(db):
    """Create second user for chat/multi-user tests."""
    return User.objects.create_user(email="user2@test.com", password="testpass123", first_name="User", last_name="Two")


@pytest.fixture
def authenticated_client(api_client, user_with_password):
    """Return an authenticated API client."""
    refresh = RefreshToken.for_user(user_with_password)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    api_client.user = user_with_password
    return api_client


@pytest.fixture
def admin_client(api_client, admin_user):
    """Return an authenticated admin API client."""
    # Set password for admin user
    admin_user.set_password("adminpass123")
    admin_user.save()

    refresh = RefreshToken.for_user(admin_user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    api_client.user = admin_user
    return api_client


@pytest.fixture
def multiple_users(db):
    """Create multiple users for list/pagination tests."""
    return baker.make(User, _quantity=10)


@pytest.fixture
def jwt_tokens(user_with_password):
    """Generate JWT tokens for a user."""
    refresh = RefreshToken.for_user(user_with_password)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "user": user_with_password,
    }


@pytest.fixture(autouse=True)
def enable_db_access_for_all_tests(db):
    """Automatically enable database access for all tests."""
    pass


@pytest.fixture
def disable_throttling(settings):
    """Disable API throttling for tests."""
    settings.REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"] = []
    settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {}


# ============================================================================
# Chat-specific fixtures
# ============================================================================


@pytest.fixture
def conversation(db, user1):
    """Create a conversation for testing."""
    from apps.chat.models import Conversation

    return Conversation.objects.create(name="Test Chat", created_by=user1)


@pytest.fixture
def conversation_with_participants(conversation, user1, user2):
    """Create a conversation with two participants."""
    from apps.chat.models import Participant

    Participant.objects.create(conversation=conversation, user=user1)
    Participant.objects.create(conversation=conversation, user=user2)
    return conversation


@pytest.fixture
def authenticated_chat_client(api_client, user1):
    """Return an authenticated API client for user1."""
    refresh = RefreshToken.for_user(user1)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    api_client.user = user1
    return api_client


@pytest.fixture(autouse=True)
def cleanup_redis():
    """Clean up Redis before and after each test."""
    from apps.chat.redis_store import redis_store

    redis_store.redis_client.flushdb()
    yield
    redis_store.redis_client.flushdb()
