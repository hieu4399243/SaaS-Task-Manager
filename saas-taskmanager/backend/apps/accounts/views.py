from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from .serializers import UserSerializer, UserUpdateSerializer, CustomRegisterSerializer

User = get_user_model()


class MeView(generics.RetrieveUpdateAPIView):
    """Lấy và cập nhật thông tin user hiện tại."""
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ["PUT", "PATCH"]:
            return UserUpdateSerializer
        return UserSerializer


class RegisterView(generics.CreateAPIView):
    """
    Đăng ký tài khoản mới.
    POST /api/auth/registration/
    Body: { email, full_name, password1, password2 }
    Response: { access, refresh, user }
    """
    permission_classes = [permissions.AllowAny]
    serializer_class   = CustomRegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Tạo JWT token ngay sau khi đăng ký
        refresh = RefreshToken.for_user(user)
        return Response({
            "access":  str(refresh.access_token),
            "refresh": str(refresh),
            "user":    UserSerializer(user).data,
        }, status=status.HTTP_201_CREATED)