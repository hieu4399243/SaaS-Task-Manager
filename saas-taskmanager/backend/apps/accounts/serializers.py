from rest_framework import serializers
from django.contrib.auth import get_user_model
from dj_rest_auth.registration.serializers import RegisterSerializer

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


class CustomRegisterSerializer(RegisterSerializer):
    username   = None
    full_name  = serializers.CharField(max_length=150, required=True)

    def get_cleaned_data(self):
        data = super().get_cleaned_data()
        data["full_name"] = self.validated_data.get("full_name", "")
        return data

    def save(self, request):
        user = super().save(request)
        user.full_name = self.cleaned_data.get("full_name", "")
        user.save()
        return user
    