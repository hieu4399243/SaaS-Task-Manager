from rest_framework import serializers
from .models import Project, Board



class BoardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Board
        fields = ["id", "name", "color", "order"]


class ProjectSerializer(serializers.ModelSerializer):
    boards = BoardSerializer(many=True, read_only=True)

    class Meta:
        model = Project
        fields = [
            "id", "name", "description", "color", "icon",
            "status", "created_by", "created_at", "updated_at", "boards",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]


class ProjectCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ["id", "name", "description", "color", "icon", "status"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        workspace = self.context["workspace"]
        validated_data["workspace"] = workspace
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)