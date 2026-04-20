from rest_framework import generics, permissions, status
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from apps.workspaces.models import Workspace, WorkspaceMember
from .models import Project, Board
from .serializers import ProjectSerializer, ProjectCreateSerializer, BoardSerializer


def check_workspace_access(workspace_slug, user):
    ws = get_object_or_404(Workspace, slug=workspace_slug)
    get_object_or_404(WorkspaceMember, workspace=ws, user=user)
    return ws


class ProjectListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        return ProjectCreateSerializer if self.request.method == "POST" else ProjectSerializer

    def get_queryset(self):
        ws_slug = self.kwargs["workspace_slug"]
        ws = get_object_or_404(Workspace, slug=ws_slug, members__user=self.request.user)
        return Project.objects.filter(workspace=ws).prefetch_related("boards")

    def create(self, request, *args, **kwargs):
        workspace = check_workspace_access(kwargs["workspace_slug"], request.user)
        serializer = ProjectCreateSerializer(
            data=request.data, context={"request": request, "workspace": workspace}
        )
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        return Response(ProjectSerializer(project).data, status=201)


class ProjectDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = ProjectSerializer

    def get_queryset(self):
        return Project.objects.filter(workspace__members__user=self.request.user)


class BoardListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = BoardSerializer

    def get_queryset(self):
        return Board.objects.filter(
            project_id=self.kwargs["project_id"],
            project__workspace__members__user=self.request.user
        )

    def perform_create(self, serializer):
        project = get_object_or_404(Project, pk=self.kwargs["project_id"])
        serializer.save(project=project)


class BoardDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = BoardSerializer

    def get_queryset(self):
        return Board.objects.filter(project__workspace__members__user=self.request.user)