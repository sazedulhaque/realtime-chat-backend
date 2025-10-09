"""
Test cases for User API endpoints.

Tests cover:
- Retrieve user details (GET)
- Update user (PUT, PATCH)
- Permissions and authentication
- Email validation
"""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from model_bakery import baker
from rest_framework import status

User = get_user_model()


@pytest.mark.api
@pytest.mark.auth
class TestUserAPI:
    """Test user details endpoint."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.url = reverse("rest_user_details")

    def test_get_user_details_authenticated(self, authenticated_client):
        """Test getting user details when authenticated."""
        response = authenticated_client.get(self.url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data["email"] == authenticated_client.user.email
        assert "id" in response.data
        assert "first_name" in response.data
        assert "last_name" in response.data

    def test_get_user_details_unauthenticated(self, api_client):
        """Test getting user details without authentication fails."""
        response = api_client.get(self.url)

        # DRF returns 403 Forbidden for unauthenticated requests with certain permission classes
        error_text = response.json().get("detail")

        assert error_text == "Authentication credentials were not provided."
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_update_email_with_patch(self, authenticated_client):
        """Test that email can be updated through this endpoint using PATCH."""
        original_email = authenticated_client.user.email
        data = {
            "email": "newemail@example.com",
        }
        response = authenticated_client.patch(self.url, data, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["email"] == "newemail@example.com"
        # Verify in database
        authenticated_client.user.refresh_from_db()
        assert authenticated_client.user.email == "newemail@example.com"
        assert authenticated_client.user.email != original_email

    def test_update_user_with_put(self, authenticated_client):
        """Test full update of user details using PUT."""
        data = {
            "email": authenticated_client.user.email,
            "first_name": "PutFirst",
            "last_name": "PutLast",
        }
        response = authenticated_client.put(self.url, data, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["first_name"] == "PutFirst"
        assert response.data["last_name"] == "PutLast"
        # Verify in database
        authenticated_client.user.refresh_from_db()
        assert authenticated_client.user.first_name == "PutFirst"
        assert authenticated_client.user.last_name == "PutLast"

    def test_partial_update_with_patch(self, authenticated_client):
        """Test partial update of user details using PATCH."""
        original_last_name = authenticated_client.user.last_name
        data = {
            "first_name": "PatchedFirst",
        }
        response = authenticated_client.patch(self.url, data, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["first_name"] == "PatchedFirst"
        # Last name should remain unchanged
        authenticated_client.user.refresh_from_db()
        assert authenticated_client.user.first_name == "PatchedFirst"
        assert authenticated_client.user.last_name == original_last_name

    def test_update_with_invalid_email(self, authenticated_client):
        """Test updating with invalid email format fails."""
        data = {
            "email": "not-a-valid-email",
        }
        response = authenticated_client.patch(self.url, data, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data

    def test_get_returns_correct_fields(self, authenticated_client):
        """Test GET returns all expected user fields."""
        response = authenticated_client.get(self.url)

        assert response.status_code == status.HTTP_200_OK
        # Verify all expected fields are present
        expected_fields = ["id", "email", "first_name", "last_name"]
        for field in expected_fields:
            assert field in response.data

    def test_update_email_to_duplicate(self, authenticated_client, db):
        """Test updating email to one that already exists."""
        # Create another user with a specific email
        existing_user = baker.make(User, email="existing@example.com")

        data = {
            "email": "existing@example.com",
        }
        response = authenticated_client.patch(self.url, data, format="json")

        # Should fail due to unique constraint
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data
