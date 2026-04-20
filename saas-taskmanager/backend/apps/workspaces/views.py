from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from .models import Workspace, WorkspaceMember
from .serializers import (
    WorkspaceSerializer, WorkspaceCreateSerializer,
    WorkspaceMemberSerializer, InviteMemberSerializer,
)
from .permissions import IsWorkspaceAdminOrOwner

User = get_user_model()


class WorkspaceListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        return WorkspaceCreateSerializer if self.request.method == "POST" else WorkspaceSerializer

    def get_queryset(self):
        return Workspace.objects.filter(members__user=self.request.user).distinct()

    def create(self, request, *args, **kwargs):
        serializer = WorkspaceCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        workspace = serializer.save()
        return Response(WorkspaceSerializer(workspace, context={"request": request}).data, status=201)


class WorkspaceDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = WorkspaceSerializer
    lookup_field       = "slug"

    def get_queryset(self):
        return Workspace.objects.filter(members__user=self.request.user)


class WorkspaceMemberListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = WorkspaceMemberSerializer

    def get_queryset(self):
        return WorkspaceMember.objects.filter(
            workspace__slug=self.kwargs["slug"],
            workspace__members__user=self.request.user
        ).select_related("user")


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def invite_member(request, slug):
    workspace = Workspace.objects.get(slug=slug)
    # Kiểm tra quyền admin/owner
    if not WorkspaceMember.objects.filter(workspace=workspace, user=request.user, role__in=["owner","admin"]).exists():
        return Response({"detail": "Không có quyền."}, status=403)

    serializer = InviteMemberSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        user = User.objects.get(email=serializer.validated_data["email"])
    except User.DoesNotExist:
        return Response({"detail": "Không tìm thấy user với email này."}, status=404)

    member, created = WorkspaceMember.objects.get_or_create(
        workspace=workspace, user=user,
        defaults={"role": serializer.validated_data["role"]}
    )
    if not created:
        return Response({"detail": "User đã là thành viên."}, status=400)

    return Response(WorkspaceMemberSerializer(member).data, status=201)


@api_view(["DELETE"])
@permission_classes([permissions.IsAuthenticated])
def remove_member(request, slug, user_id):
    workspace = Workspace.objects.get(slug=slug)
    if not WorkspaceMember.objects.filter(workspace=workspace, user=request.user, role__in=["owner","admin"]).exists():
        return Response({"detail": "Không có quyền."}, status=403)
    WorkspaceMember.objects.filter(workspace=workspace, user_id=user_id).delete()
    return Response(status=204)