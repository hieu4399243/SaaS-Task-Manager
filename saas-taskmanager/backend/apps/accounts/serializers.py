from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    display_name = serializers.ReadOnlyField()

    class Meta:
        model  = User
        fields = ["id", "email", "full_name", "display_name", "avatar", "bio", "date_joined"]
        read_only_fields = ["id", "email", "date_joined"]


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = User
        fields = ["full_name", "bio", "avatar"]


class CustomRegisterSerializer(serializers.Serializer):
    """
    Serializer đăng ký tự viết — không import từ dj_rest_auth.registration
    để tránh kéo theo allauth.socialaccount cần thư viện requests riêng.
    """
    email     = serializers.EmailField(required=True)
    full_name = serializers.CharField(max_length=150, required=True)
    password1 = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)

    def validate(self, data):
        if data["password1"] != data["password2"]:
            raise serializers.ValidationError({"password2": "Mật khẩu không khớp."})
        return data

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email này đã được sử dụng.")
        return value

    def save(self, request=None):
        return User.objects.create_user(
            email     = self.validated_data["email"],
            password  = self.validated_data["password1"],
            full_name = self.validated_data["full_name"],
        )