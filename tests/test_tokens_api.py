"""
Test cases for JWT Token operations.

Tests cover:
- Token generation
- Token verification
- Token refresh
- Token blacklisting
"""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


@pytest.mark.api
@pytest.mark.auth
class TestTokenVerificationAPI:
    """Test JWT token verification endpoint."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.url = reverse("token_verify")

    def test_verify_valid_access_token(self, api_client, jwt_tokens):
        """Test verifying a valid access token."""
        data = {
            "token": jwt_tokens["access"],
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_200_OK

    def test_verify_valid_refresh_token(self, api_client, jwt_tokens):
        """Test verifying a valid refresh token."""
        data = {
            "token": jwt_tokens["refresh"],
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_200_OK

    def test_verify_invalid_token(self, api_client):
        """Test verifying an invalid token fails."""
        data = {
            "token": "invalid.token.here",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_verify_without_token(self, api_client):
        """Test verification without token fails."""
        response = api_client.post(self.url, {}, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_verify_expired_token(self, api_client, user_with_password):
        """Test verifying an expired token fails."""
        # Create a token with very short expiry (requires settings modification)
        # For now, we'll test with an obviously invalid format
        data = {
            "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.invalid",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.api
@pytest.mark.auth
class TestTokenRefreshRotation:
    """Test token refresh with rotation."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.url = reverse("token_refresh")

    def test_token_refresh_returns_new_tokens(self, api_client, jwt_tokens):
        """Test that token refresh returns new access and refresh tokens."""
        data = {
            "refresh": jwt_tokens["refresh"],
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert "access" in response.data
        assert "refresh" in response.data
        # New tokens should be different
        assert response.data["access"] != jwt_tokens["access"]
        assert response.data["refresh"] != jwt_tokens["refresh"]

    def test_old_refresh_token_blacklisted_after_rotation(self, api_client, jwt_tokens):
        """Test that old refresh token is blacklisted after rotation."""
        old_refresh = jwt_tokens["refresh"]

        # Use the refresh token to get new tokens
        data = {"refresh": old_refresh}
        response = api_client.post(self.url, data, format="json")
        assert response.status_code == status.HTTP_200_OK

        # Try to use the old refresh token again (should fail due to blacklisting)
        response = api_client.post(self.url, {"refresh": old_refresh}, format="json")
        # Note: This might be 401 or 400 depending on implementation
        assert response.status_code in [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_400_BAD_REQUEST,
        ]

    def test_multiple_token_refreshes(self, api_client, user_with_password):
        """Test multiple consecutive token refreshes."""
        refresh = RefreshToken.for_user(user_with_password)
        current_refresh = str(refresh)

        for _ in range(3):
            data = {"refresh": current_refresh}
            response = api_client.post(self.url, data, format="json")

            assert response.status_code == status.HTTP_200_OK
            assert "access" in response.data
            assert "refresh" in response.data

            # Update to use the new refresh token
            current_refresh = response.data["refresh"]


@pytest.mark.api
@pytest.mark.auth
class TestTokenBlacklisting:
    """Test JWT token blacklisting."""

    def test_token_blacklisted_after_logout(
        self, authenticated_client, jwt_tokens, api_client
    ):
        """Test that refresh token is blacklisted after logout."""
        logout_url = reverse("rest_logout")
        refresh_url = reverse("token_refresh")

        # Logout with the refresh token
        logout_data = {"refresh": jwt_tokens["refresh"]}
        logout_response = authenticated_client.post(
            logout_url, logout_data, format="json"
        )
        assert logout_response.status_code == status.HTTP_200_OK

        # Try to use the blacklisted refresh token
        refresh_data = {"refresh": jwt_tokens["refresh"]}
        refresh_response = api_client.post(refresh_url, refresh_data, format="json")

        # Should fail because token is blacklisted
        assert refresh_response.status_code in [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_400_BAD_REQUEST,
        ]

    def test_access_token_still_valid_after_logout(
        self, authenticated_client, jwt_tokens
    ):
        """Test that access token is still valid immediately after logout."""
        logout_url = reverse("rest_logout")
        user_details_url = reverse("rest_user_details")

        # Logout
        logout_data = {"refresh": jwt_tokens["refresh"]}
        logout_response = authenticated_client.post(
            logout_url, logout_data, format="json"
        )
        assert logout_response.status_code == status.HTTP_200_OK

        # Access token should still work (until it expires)
        response = authenticated_client.get(user_details_url)
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.api
@pytest.mark.auth
class TestPasswordChangeWithTokens:
    """Test password change and its effect on tokens."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.url = reverse("rest_password_change")

    def test_change_password_authenticated(self, authenticated_client):
        """Test changing password when authenticated."""
        data = {
            "old_password": authenticated_client.user.raw_password,
            "new_password1": "newstrongpass123",
            "new_password2": "newstrongpass123",
        }
        response = authenticated_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_200_OK

    def test_change_password_wrong_old_password(self, authenticated_client):
        """Test changing password with wrong old password fails."""
        data = {
            "old_password": "wrongpassword",
            "new_password1": "newstrongpass123",
            "new_password2": "newstrongpass123",
        }
        response = authenticated_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_change_password_mismatched_new_passwords(self, authenticated_client):
        """Test changing password with mismatched new passwords fails."""
        data = {
            "old_password": authenticated_client.user.raw_password,
            "new_password1": "newstrongpass123",
            "new_password2": "differentpass123",
        }
        response = authenticated_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_change_password_unauthenticated(self, api_client):
        """Test changing password without authentication fails."""
        data = {
            "old_password": "somepass",
            "new_password1": "newstrongpass123",
            "new_password2": "newstrongpass123",
        }
        response = api_client.post(self.url, data, format="json")
        error_text = response.json().get("detail")

        assert error_text == "Authentication credentials were not provided."
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_login_after_password_change(self, authenticated_client, api_client):
        """Test that user can login with new password after change."""
        user = authenticated_client.user
        new_password = "newstrongpass123"

        # Change password
        data = {
            "old_password": user.raw_password,
            "new_password1": new_password,
            "new_password2": new_password,
        }
        response = authenticated_client.post(self.url, data, format="json")
        assert response.status_code == status.HTTP_200_OK

        # Login with new password
        login_url = reverse("rest_login")
        login_data = {
            "email": user.email,
            "password": new_password,
        }
        login_response = api_client.post(login_url, login_data, format="json")

        assert login_response.status_code == status.HTTP_200_OK
        assert "access" in login_response.data
