from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Task, Comment, Attachment, Label
from .serializers import (
    TaskSerializer, TaskDetailSerializer, CommentSerializer,
    AttachmentSerializer, LabelSerializer, TaskBulkUpdateSerializer,
)
from .filters import TaskFilter
from apps.projects.models import Project


class TaskListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    filterset_class    = TaskFilter
    search_fields      = ["title", "description"]
    ordering_fields    = ["created_at", "due_date", "priority", "order"]

    def get_serializer_class(self):
        return TaskSerializer

    def get_queryset(self):
        return Task.objects.filter(
            project_id=self.kwargs["project_id"],
            project__workspace__members__user=self.request.user,
            parent__isnull=True,
            is_archived=False,
        ).select_related("assignee", "board").prefetch_related("labels")

    def perform_create(self, serializer):
        project = get_object_or_404(
            Project,
            pk=self.kwargs["project_id"],
            workspace__members__user=self.request.user
        )
        serializer.save(project=project, created_by=self.request.user)


class TaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "GET":
            return TaskDetailSerializer
        return TaskSerializer

    def get_queryset(self):
        return Task.objects.filter(
            project__workspace__members__user=self.request.user
        ).select_related("assignee", "board").prefetch_related("labels", "comments", "attachments")


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def bulk_update_tasks(request, project_id):
    """Cập nhật order/board sau khi drag-and-drop"""
    serializer = TaskBulkUpdateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    for item in serializer.validated_data["tasks"]:
        Task.objects.filter(
            pk=item["id"],
            project_id=project_id,
            project__workspace__members__user=request.user
        ).update(
            order=item.get("order", 0),
            board_id=item.get("board_id"),
            status=item.get("status", "todo"),
        )
    return Response({"detail": "Đã cập nhật."})


class CommentListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = CommentSerializer

    def get_queryset(self):
        return Comment.objects.filter(
            task_id=self.kwargs["task_id"],
            task__project__workspace__members__user=self.request.user
        )

    def perform_create(self, serializer):
        task = get_object_or_404(Task, pk=self.kwargs["task_id"])
        serializer.save(task=task, author=self.request.user)


class CommentDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = CommentSerializer

    def get_queryset(self):
        return Comment.objects.filter(author=self.request.user)


class AttachmentCreateView(generics.CreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = AttachmentSerializer

    def perform_create(self, serializer):
        task = get_object_or_404(Task, pk=self.kwargs["task_id"])
        serializer.save(
            task=task,
            uploaded_by=self.request.user,
            filename=self.request.FILES["file"].name
        )


class LabelListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = LabelSerializer

    def get_queryset(self):
        return Label.objects.filter(project_id=self.kwargs["project_id"])

    def perform_create(self, serializer):
        project = get_object_or_404(Project, pk=self.kwargs["project_id"])
        serializer.save(project=project)