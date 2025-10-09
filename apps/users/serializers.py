from typing import Any

from dj_rest_auth.registration.serializers import (
    RegisterSerializer as DefaultRegisterSerializer,
)
from dj_rest_auth.serializers import LoginSerializer as DefaultLoginSerializer
from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = [
            "id",
            "first_name",
            "last_name",
            "email",
        ]


class LoginSerializer(DefaultLoginSerializer):
    email = serializers.EmailField(required=True)
    username = None

    def get_cleaned_data(self):
        data_dict = super().get_cleaned_data()
        data_dict.pop("username", None)
        return data_dict


class RegisterSerializer(DefaultRegisterSerializer):
    """Custom registration serializer that uses email instead of username."""

    username = None  # Explicitly remove username field
    email = serializers.EmailField(required=True)
    first_name = serializers.CharField(required=False, max_length=30)
    last_name = serializers.CharField(required=False, max_length=30)

    def validate_email(self, email):
        """Validate that the email is unique."""
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return email

    def get_cleaned_data(self):
        """Return cleaned data without username."""
        return {
            "email": self.validated_data.get("email", ""),
            "password1": self.validated_data.get("password1", ""),
            "first_name": self.validated_data.get("first_name", ""),
            "last_name": self.validated_data.get("last_name", ""),
        }

    def save(self, request):
        """Create user with email instead of username."""
        from django.db import IntegrityError

        cleaned_data = self.get_cleaned_data()

        # Double-check email uniqueness before creating user
        if User.objects.filter(email=cleaned_data["email"]).exists():
            raise serializers.ValidationError(
                {"email": ["A user with this email already exists."]}
            )

        try:
            user = User.objects.create_user(
                email=cleaned_data["email"],
                password=cleaned_data["password1"],
                first_name=cleaned_data.get("first_name", ""),
                last_name=cleaned_data.get("last_name", ""),
            )
            return user
        except IntegrityError:
            raise serializers.ValidationError(
                {"email": ["A user with this email already exists."]}
            )


class CustomSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name")


class LogoutSerializer(serializers.Serializer):
    """
    Serializer for logout endpoint with proper validation.

    Validates and blacklists the refresh token.
    """

    refresh = serializers.CharField(
        required=True,
        help_text="The refresh token to be blacklisted",
        error_messages={
            "required": "Refresh token is required.",
            "blank": "Refresh token cannot be blank.",
        },
    )

    def validate_refresh(self, value):
        """Validate the refresh token format and authenticity."""
        if not value:
            raise ValidationError("Refresh token cannot be empty.")

        try:
            # Try to create a RefreshToken object to validate format
            token = RefreshToken(value)
            return value
        except TokenError as e:
            raise ValidationError(f"Invalid or expired refresh token: {str(e)}")
        except Exception as e:
            raise ValidationError(f"Invalid token format: {str(e)}")

    def save(self, **kwargs):
        """Blacklist the refresh token."""
        try:
            token = RefreshToken(self.validated_data["refresh"])
            token.blacklist()
        except TokenError as e:
            raise ValidationError(f"Token could not be blacklisted: {str(e)}")
        except Exception as e:
            raise ValidationError(f"An error occurred during logout: {str(e)}")
