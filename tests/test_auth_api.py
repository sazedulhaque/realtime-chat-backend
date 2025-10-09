"""
Test cases for Authentication API endpoints.

Tests cover:
- User registration
- User login
- User logout
- Token refresh
- Password change
"""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from model_bakery import baker
from rest_framework import status

User = get_user_model()


@pytest.mark.api
@pytest.mark.auth
class TestRegistrationAPI:
    """Test user registration endpoint."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.url = reverse("rest_register")

    def test_register_user_success(self, api_client):
        """Test successful user registration."""
        data = {
            "email": "newuser@example.com",
            "password1": "strongpass123",
            "password2": "strongpass123",
            "first_name": "New",
            "last_name": "User",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert "access" in response.data
        assert "refresh" in response.data
        assert User.objects.filter(email="newuser@example.com").exists()

    def test_register_user_with_duplicate_email(self, api_client, user):
        """Test registration with existing email fails."""
        data = {
            "email": user.email,
            "password1": "strongpass123",
            "password2": "strongpass123",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data

    def test_register_user_with_mismatched_passwords(self, api_client):
        """Test registration with mismatched passwords fails."""
        data = {
            "email": "newuser@example.com",
            "password1": "strongpass123",
            "password2": "differentpass123",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_user_with_weak_password(self, api_client):
        """Test registration with weak password fails."""
        data = {
            "email": "newuser@example.com",
            "password1": "123",
            "password2": "123",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_user_without_email(self, api_client):
        """Test registration without email fails."""
        data = {
            "password1": "strongpass123",
            "password2": "strongpass123",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data

    def test_register_user_with_invalid_email(self, api_client):
        """Test registration with invalid email fails."""
        data = {
            "email": "not-an-email",
            "password1": "strongpass123",
            "password2": "strongpass123",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data


@pytest.mark.api
@pytest.mark.auth
class TestLoginAPI:
    """Test user login endpoint."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.url = reverse("rest_login")

    def test_login_success(self, api_client, user_with_password):
        """Test successful user login."""
        data = {
            "email": user_with_password.email,
            "password": user_with_password.raw_password,
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert "access" in response.data
        assert "refresh" in response.data
        assert "user" in response.data
        assert response.data["user"]["email"] == user_with_password.email

    def test_login_with_invalid_credentials(self, api_client, user_with_password):
        """Test login with wrong password fails."""
        data = {
            "email": user_with_password.email,
            "password": "wrongpassword",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_login_with_nonexistent_user(self, api_client):
        """Test login with non-existent user fails."""
        data = {
            "email": "nonexistent@example.com",
            "password": "somepassword",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_login_without_email(self, api_client):
        """Test login without email fails."""
        data = {
            "password": "somepassword",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data

    def test_login_without_password(self, api_client, user_with_password):
        """Test login without password fails."""
        data = {
            "email": user_with_password.email,
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "password" in response.data

    def test_login_inactive_user(self, api_client, db):
        """Test login with inactive user fails."""
        inactive_user = User.objects.create_user(
            email="inactive@example.com",
            password="testpass123",
            is_active=False,
        )
        data = {
            "email": inactive_user.email,
            "password": "testpass123",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.api
@pytest.mark.auth
class TestLogoutAPI:
    """Test user logout endpoint."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.url = reverse("rest_logout")

    def test_logout_success(self, authenticated_client, jwt_tokens):
        """Test successful user logout."""
        data = {
            "refresh": jwt_tokens["refresh"],
        }
        response = authenticated_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert "Successfully logged out" in response.data["detail"]

    def test_logout_with_invalid_refresh_token(self, api_client):
        """Test logout without authentication fails."""
        data = {
            "refresh": "fake-token",
        }
        response = api_client.post(self.url, data, format="json")

        error_text = response.json().get("refresh")

        assert error_text == ["Invalid or expired refresh token: Token is invalid"]
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_logout_without_refresh_token(self, authenticated_client):
        """Test logout without refresh token in body fails."""
        response = authenticated_client.post(self.url, {}, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.api
@pytest.mark.auth
class TestTokenRefreshAPI:
    """Test JWT token refresh endpoint."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.url = reverse("token_refresh")

    def test_refresh_token_success(self, api_client, jwt_tokens):
        """Test successful token refresh."""
        data = {
            "refresh": jwt_tokens["refresh"],
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert "access" in response.data
        assert "refresh" in response.data

    def test_refresh_with_invalid_token(self, api_client):
        """Test refresh with invalid token fails."""
        data = {
            "refresh": "invalid-token",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_refresh_without_token(self, api_client):
        """Test refresh without token fails."""
        response = api_client.post(self.url, {}, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.api
@pytest.mark.auth
class TestTokenVerifyAPI:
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
            "token": "invalid-token-string",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "detail" in response.data

    def test_verify_without_token(self, api_client):
        """Test verify without token fails."""
        response = api_client.post(self.url, {}, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "token" in response.data

    def test_verify_empty_token(self, api_client):
        """Test verifying an empty token fails."""
        data = {
            "token": "",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "token" in response.data

    def test_verify_malformed_token(self, api_client):
        """Test verifying a malformed token fails."""
        data = {
            "token": "not.a.jwt",
        }
        response = api_client.post(self.url, data, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
