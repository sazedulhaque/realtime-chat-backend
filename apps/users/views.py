import logging

from dj_rest_auth.views import LogoutView as DefaultLogoutView
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import filters as rest_filters
from rest_framework import pagination, permissions, serializers, status, viewsets
from rest_framework.response import Response

from apps.users.serializers import UserSerializer

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


class RefreshTokenSerializer(serializers.Serializer):
    """Serializer for logout request body."""

    refresh = serializers.CharField(
        required=True,
        help_text="The refresh token to be blacklisted",
        style={"input_type": "text"},
    )


class LogoutView(DefaultLogoutView):
    """
    Custom logout view with proper Swagger documentation.
    Logs out the user by blacklisting the refresh token.
    """

    # Only allow POST method
    http_method_names = ["post"]

    @extend_schema(
        request=RefreshTokenSerializer,
        responses={
            200: {"description": "Successfully logged out"},
            401: {"description": "Unauthorized - Invalid or missing token"},
        },
        description="Logout user and blacklist the refresh token. "
        "Requires access token in Authorization header and refresh token in request body.",
        tags=["Authentication"],
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class UserBaseViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.AllowAny]
    filter_backends = (rest_filters.SearchFilter, rest_filters.OrderingFilter)
    pagination_class = pagination.LimitOffsetPagination
    ordering_fields = ["-created_at"]
    lookup_field = "id"


class UserViewSet(UserBaseViewSet):
    serializer_class = UserSerializer
    queryset = serializer_class.Meta.model.objects.all()
