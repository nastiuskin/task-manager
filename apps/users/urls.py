from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.users.serializers import UserListSerializer
from apps.users.views import RegisterUserView, UserListView

urlpatterns = [
    path("/login", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("/register", RegisterUserView.as_view(),  name="token_register"),
    path("/token/refresh", TokenRefreshView.as_view(), name="token_refresh"),
    path("",UserListView.as_view(), name="users"),
]
