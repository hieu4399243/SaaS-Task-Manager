from django.urls import path
from . import views

urlpatterns = [
    path("workspaces/<slug:workspace_slug>/projects/",         views.ProjectListCreateView.as_view(), name="project-list"),
    path("projects/<uuid:pk>/",                                views.ProjectDetailView.as_view(),     name="project-detail"),
    path("projects/<uuid:project_id>/boards/",                 views.BoardListCreateView.as_view(),   name="board-list"),
    path("boards/<uuid:pk>/",                                  views.BoardDetailView.as_view(),       name="board-detail"),
]