import uuid
from django.db import models
from django.conf import settings


class Label(models.Model):
    id      = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="labels")
    name    = models.CharField(max_length=50)
    color   = models.CharField(max_length=7, default="#94a3b8")

    def __str__(self):
        return self.name


class Task(models.Model):
    PRIORITY_CHOICES = [
        ("none",   "Không"),
        ("low",    "Thấp"),
        ("medium", "Trung bình"),
        ("high",   "Cao"),
        ("urgent", "Khẩn cấp"),
    ]
    STATUS_CHOICES = [
        ("todo",        "Cần làm"),
        ("in_progress", "Đang làm"),
        ("in_review",   "Đang review"),
        ("done",        "Hoàn thành"),
        ("cancelled",   "Đã huỷ"),
    ]

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project     = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="tasks")
    board       = models.ForeignKey(
        "projects.Board", on_delete=models.SET_NULL, null=True, blank=True, related_name="tasks"
    )
    title       = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status      = models.CharField(max_length=20, choices=STATUS_CHOICES, default="todo")
    priority    = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default="none")
    assignee    = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="assigned_tasks"
    )
    labels      = models.ManyToManyField(Label, blank=True, related_name="tasks")
    due_date    = models.DateField(null=True, blank=True)
    order       = models.PositiveIntegerField(default=0)
    parent      = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="subtasks"
    )
    is_archived = models.BooleanField(default=False)
    created_by  = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="created_tasks"
    )
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "-created_at"]

    def __str__(self):
        return self.title

    @property
    def is_overdue(self):
        from django.utils import timezone
        if self.due_date and self.status not in ("done", "cancelled"):
            return self.due_date < timezone.now().date()
        return False


class Comment(models.Model):
    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task       = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="comments")
    author     = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content    = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]


class Attachment(models.Model):
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task        = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="attachments")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    file        = models.FileField(upload_to="attachments/")
    filename    = models.CharField(max_length=255)
    created_at  = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.filename