from django.contrib.auth.models import User
from rest_framework import serializers

from apps.tasks.models import Comment, Task


class TaskSerializer(serializers.ModelSerializer):
    owner = serializers.CharField(source='assigned_to.get_full_name', read_only=True)

    class Meta:
        model = Task
        fields = ['id', 'title', 'description', 'status', 'assigned_to', 'owner', 'created_at']


class CreateTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ['title', 'description']

    def validate_title(self, value):
        if not value.strip():
            raise serializers.ValidationError('Title cannot be empty')
        return value


class TaskListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ['id', 'title']


class AssignTaskSerializer(serializers.ModelSerializer):
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='assigned_to',
    )

    class Meta:
        model = Task
        fields = ['user_id']


class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'author', 'description', 'created_at']
        read_only_fields = ['id', 'author', 'created_at']

    def validate_description(self, value):
        if not value.strip():
            raise serializers.ValidationError('Comment cannot be empty')
        return value
