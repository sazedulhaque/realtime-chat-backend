import logging

from dj_rest_auth.views import LogoutView as DefaultLogoutView
from drf_spectacular.utils import extend_schema
from rest_framework import filters as rest_filters
from rest_framework import pagination, permissions, status, viewsets
from rest_framework.response import Response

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


class UserBaseViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.AllowAny]
    filter_backends = (rest_filters.SearchFilter, rest_filters.OrderingFilter)
    pagination_class = pagination.LimitOffsetPagination
    ordering_fields = ["-created_at"]
    lookup_field = "id"


class UserViewSet(UserBaseViewSet):
    serializer_class = UserSerializer
    queryset = serializer_class.Meta.model.objects.all()
