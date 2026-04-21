from django.contrib import admin
from .models import Task, Comment, Label, Attachment


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display  = ["title", "project", "status", "priority", "assignee", "due_date", "is_archived"]
    list_filter   = ["status", "priority", "is_archived"]
    search_fields = ["title", "description"]
    raw_id_fields = ["assignee", "created_by"]


@admin.register(Label)
class LabelAdmin(admin.ModelAdmin):
    list_display = ["name", "project", "color"]