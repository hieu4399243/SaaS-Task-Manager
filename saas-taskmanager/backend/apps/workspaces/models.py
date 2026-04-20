import uuid
from django.db import models
from django.conf import settings
from django.utils.text import slugify


class Workspace(models.Model):
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name        = models.CharField(max_length=100)
    slug        = models.SlugField(unique=True, max_length=120)
    description = models.TextField(blank=True)
    logo        = models.ImageField(upload_to="workspaces/", blank=True, null=True)
    owner       = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_workspaces"
    )
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            i = 1
            while Workspace.objects.filter(slug=slug).exists():
                slug = f"{base}-{i}"
                i += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class WorkspaceMember(models.Model):
    ROLE_CHOICES = [
        ("owner",  "Owner"),
        ("admin",  "Admin"),
        ("member", "Member"),
        ("viewer", "Viewer"),
    ]
    workspace  = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="members")
    user       = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workspace_memberships"
    )
    role       = models.CharField(max_length=20, choices=ROLE_CHOICES, default="member")
    joined_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("workspace", "user")

    def __str__(self):
        return f"{self.user.email} @ {self.workspace.name} [{self.role}]"