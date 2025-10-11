"""
URL configuration for chat app.
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.chat.views import ConversationViewSet

app_name = "chat"

router = DefaultRouter()
router.register(r"conversations", ConversationViewSet, basename="conversation")

urlpatterns = [
    path("", include(router.urls)),
]
