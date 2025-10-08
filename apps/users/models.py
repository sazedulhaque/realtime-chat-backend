import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.users.managers import UserManager


class User(AbstractUser):
    username = None
    email = models.EmailField(
        verbose_name="email address",
        max_length=255,
        unique=True,
        help_text=_("username@domain.com or .net etc"),
    )
    is_active = models.BooleanField(default=True)
    is_admin = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email

    # def save(self, *args, **kwargs):
    #     # Auto-generate username from email to avoid conflicts
    #     if not self.username:
    #         self.username = self.email
    #     super().save(*args, **kwargs)
