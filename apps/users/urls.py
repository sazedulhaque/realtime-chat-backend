from rest_framework import routers

from apps.users import views

router = routers.SimpleRouter()
router.register("v1/user", views.UserViewSet, basename="user")
urlpatterns = router.urls
