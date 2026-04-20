from rest_framework import permissions
from .models import WorkspaceMember


def get_member(workspace_id, user):
    return WorkspaceMember.objects.filter(workspace_id=workspace_id, user=user).first()


class IsWorkspaceMember(permissions.BasePermission):
    def has_permission(self, request, view):
        workspace_id = view.kwargs.get("workspace_id") or view.kwargs.get("pk")
        return WorkspaceMember.objects.filter(workspace_id=workspace_id, user=request.user).exists()


class IsWorkspaceAdminOrOwner(permissions.BasePermission):
    def has_permission(self, request, view):
        workspace_id = view.kwargs.get("workspace_id") or view.kwargs.get("pk")
        return WorkspaceMember.objects.filter(
            workspace_id=workspace_id, user=request.user, role__in=["owner", "admin"]
        ).exists()