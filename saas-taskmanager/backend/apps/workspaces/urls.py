from django.urls import path
from . import views

urlpatterns = [
    path("workspaces/",                              views.WorkspaceListCreateView.as_view(),  name="workspace-list"),
    path("workspaces/<slug:slug>/",                  views.WorkspaceDetailView.as_view(),       name="workspace-detail"),
    path("workspaces/<slug:slug>/members/",          views.WorkspaceMemberListView.as_view(),   name="workspace-members"),
    path("workspaces/<slug:slug>/members/invite/",   views.invite_member,                       name="workspace-invite"),
    path("workspaces/<slug:slug>/members/<uuid:user_id>/", views.remove_member,                name="workspace-remove-member"),
]