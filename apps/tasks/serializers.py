from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework import serializers

from apps.tasks.models import Comment, Task, TimeLog


class TaskSerializer(serializers.ModelSerializer):
    owner = serializers.CharField(source="assigned_to.get_full_name", read_only=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "status",
            "assigned_to",
            "owner",
            "created_at",
        ]


class CreateTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["title", "description"]

    def validate_title(self, value):
        if not value.strip():
            raise serializers.ValidationError("Title cannot be empty")
        return value


class TaskListSerializer(serializers.ModelSerializer):
    total_duration_minutes = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "status",
            "assigned_to",
            "total_duration_minutes",
        ]


class AssignTaskSerializer(serializers.ModelSerializer):
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source="assigned_to",
    )

    class Meta:
        model = Task
        fields = ["user_id"]


class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ["id", "author", "description", "created_at"]
        read_only_fields = ["id", "author", "created_at"]

    def validate_description(self, value):
        if not value.strip():
            raise serializers.ValidationError("Comment cannot be empty")
        return value


class TimeLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = TimeLog
        fields = [
            "id",
            "task",
            "user",
            "date",
            "duration_minutes",
            "started_at",
            "stopped_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "task",
            "date",
            "duration_minutes",
            "started_at",
            "stopped_at",
        ]


class ManualTimeLogSerializer(serializers.ModelSerializer):
    date = serializers.DateField()
    duration_minutes = serializers.IntegerField(min_value=1)

    def validate_date(self, value):
        if value > timezone.now().date():
            raise serializers.ValidationError("Date cannot be in the future")
        return value

    class Meta:
        model = TimeLog
        fields = ["date", "duration_minutes"]
