from rest_framework import serializers
from .models import Workspace, WorkspaceMember
from apps.accounts.serializers import UserSerializer


class WorkspaceMemberSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model  = WorkspaceMember
        fields = ["id", "user", "role", "joined_at"]


class WorkspaceSerializer(serializers.ModelSerializer):
    owner        = UserSerializer(read_only=True)
    member_count = serializers.SerializerMethodField()
    my_role      = serializers.SerializerMethodField()

    class Meta:
        model  = Workspace
        fields = ["id", "name", "slug", "description", "logo", "owner", "member_count", "my_role", "created_at"]
        read_only_fields = ["id", "slug", "owner", "created_at"]

    def get_member_count(self, obj):
        return obj.members.count()

    def get_my_role(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            m = obj.members.filter(user=request.user).first()
            return m.role if m else None
        return None


class WorkspaceCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Workspace
        fields = ["name", "description", "logo"]

    def create(self, validated_data):
        user = self.context["request"].user
        workspace = Workspace.objects.create(owner=user, **validated_data)
        WorkspaceMember.objects.create(workspace=workspace, user=user, role="owner")
        return workspace


class InviteMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role  = serializers.ChoiceField(choices=["admin", "member", "viewer"], default="member")