import logging

from dj_rest_auth.views import LogoutView as DefaultLogoutView
from rest_framework import filters as rest_filters
from rest_framework import pagination, permissions, status
from rest_framework.mixins import ListModelMixin
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from apps.users.serializers import LogoutSerializer, UserSerializer

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


class LogoutView(DefaultLogoutView):
    """
    Custom logout view with proper validation and error handling.
    Logs out the user by blacklisting the refresh token.
    """

    serializer_class = LogoutSerializer
    # Only allow POST method
    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        """Handle logout with proper validation."""
        # Validate the request data
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response(
                {"detail": "Successfully logged out."},
                status=status.HTTP_200_OK,
            )
        return Response


class UserBaseViewSet(ListModelMixin, GenericViewSet):
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = (rest_filters.SearchFilter, rest_filters.OrderingFilter)
    pagination_class = pagination.LimitOffsetPagination
    search_fields = ["email", "first_name", "last_name"]
    ordering_fields = ["-date_joined"]
    ordering = ["-date_joined"]
    lookup_field = "id"


class UserViewSet(UserBaseViewSet):
    """
    API endpoint for users.

    list: Get all users (authenticated users only)
    retrieve: Get details of a specific user
    """

    serializer_class = UserSerializer
    queryset = serializer_class.Meta.model.objects.filter(is_active=True)
