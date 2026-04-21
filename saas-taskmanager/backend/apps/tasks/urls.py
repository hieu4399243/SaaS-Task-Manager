from django.urls import path
from . import views

urlpatterns = [
    path("projects/<uuid:project_id>/tasks/",          views.TaskListCreateView.as_view(),   name="task-list"),
    path("projects/<uuid:project_id>/tasks/bulk/",     views.bulk_update_tasks,              name="task-bulk"),
    path("tasks/<uuid:pk>/",                           views.TaskDetailView.as_view(),       name="task-detail"),
    path("tasks/<uuid:task_id>/comments/",             views.CommentListCreateView.as_view(), name="comment-list"),
    path("comments/<uuid:pk>/",                        views.CommentDetailView.as_view(),    name="comment-detail"),
    path("tasks/<uuid:task_id>/attachments/",          views.AttachmentCreateView.as_view(), name="attachment-create"),
    path("projects/<uuid:project_id>/labels/",         views.LabelListCreateView.as_view(),  name="label-list"),
]