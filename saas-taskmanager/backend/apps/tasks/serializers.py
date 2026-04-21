from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Task, Comment, Attachment, Label
from apps.accounts.serializers import UserSerializer

User = get_user_model()


class LabelSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Label
        fields = ["id", "name", "color"]


class CommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model  = Comment
        fields = ["id", "author", "content", "created_at", "updated_at"]
        read_only_fields = ["id", "author", "created_at", "updated_at"]


class AttachmentSerializer(serializers.ModelSerializer):
    uploaded_by = UserSerializer(read_only=True)

    class Meta:
        model  = Attachment
        fields = ["id", "filename", "file", "uploaded_by", "created_at"]
        read_only_fields = ["id", "uploaded_by", "created_at"]


class TaskSerializer(serializers.ModelSerializer):
    assignee     = UserSerializer(read_only=True)
    assignee_id  = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    labels       = LabelSerializer(many=True, read_only=True)
    label_ids    = serializers.ListField(child=serializers.UUIDField(), write_only=True, required=False)
    subtask_count = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()
    is_overdue   = serializers.ReadOnlyField()

    class Meta:
        model  = Task
        fields = [
            "id", "title", "description", "status", "priority",
            "assignee", "assignee_id", "labels", "label_ids",
            "due_date", "order", "board", "parent",
            "subtask_count", "comment_count", "is_overdue",
            "is_archived", "created_by", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def get_subtask_count(self, obj):
        return obj.subtasks.count()

    def get_comment_count(self, obj):
        return obj.comments.count()

    def update(self, instance, validated_data):
        label_ids = validated_data.pop("label_ids", None)
        assignee_id = validated_data.pop("assignee_id", ...)
        if assignee_id is not ...:
            instance.assignee_id = assignee_id
        if label_ids is not None:
            instance.labels.set(label_ids)
        return super().update(instance, validated_data)


class TaskDetailSerializer(TaskSerializer):
    """Serializer đầy đủ cho task detail — bao gồm subtasks, comments, attachments"""
    subtasks    = serializers.SerializerMethodField()
    comments    = CommentSerializer(many=True, read_only=True)
    attachments = AttachmentSerializer(many=True, read_only=True)

    class Meta(TaskSerializer.Meta):
        fields = TaskSerializer.Meta.fields + ["subtasks", "comments", "attachments"]

    def get_subtasks(self, obj):
        return TaskSerializer(obj.subtasks.all(), many=True).data


class TaskBulkUpdateSerializer(serializers.Serializer):
    """Dùng cho drag-and-drop: cập nhật order/board của nhiều task cùng lúc"""
    tasks = serializers.ListField(child=serializers.DictField())

    def validate_tasks(self, value):
        for item in value:
            if "id" not in item:
                raise serializers.ValidationError("Mỗi task cần có 'id'")
        return value