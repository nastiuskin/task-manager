from django.contrib.auth.models import User
from apps.tasks.models import Task, Comment
from rest_framework import serializers

class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = '__all__'


class CreateTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = [
            'title',
            'description',
        ]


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
    description = serializers.CharField(write_only=True)

    class Meta:
        model = Comment
        fields = [
            'id',
            'description',
        ]