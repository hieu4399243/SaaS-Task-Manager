from django.contrib import admin
from .models import Project, Board

class BoardInline(admin.TabularInline):
    model = Board
    extra = 0

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display  = ["name", "workspace", "status", "created_at"]
    list_filter   = ["status"]
    search_fields = ["name"]
    inlines       = [BoardInline]