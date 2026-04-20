from django.contrib import admin
from .models import Workspace, WorkspaceMember

class MemberInline(admin.TabularInline):
    model = WorkspaceMember
    extra = 0

@admin.register(Workspace)
class WorkspaceAdmin(admin.ModelAdmin):
    list_display  = ["name", "slug", "owner", "created_at"]
    search_fields = ["name", "owner__email"]
    inlines       = [MemberInline]