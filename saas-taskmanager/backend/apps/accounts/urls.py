from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenBlacklistView
from .views import MeView, RegisterView

urlpatterns = [
    # Auth
    path("auth/registration/", RegisterView.as_view(),       name="register"),
    path("auth/login/",        TokenObtainPairView.as_view(), name="login"),
    path("auth/token/refresh/",TokenRefreshView.as_view(),   name="token-refresh"),
    path("auth/logout/",       TokenBlacklistView.as_view(), name="logout"),

    # User
    path("users/me/",          MeView.as_view(),             name="me"),
]