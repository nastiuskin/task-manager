from django.contrib.auth.models import User
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from apps.tasks.models import Comment, Task
from apps.tasks.serializers import (
    AssignTaskSerializer,
    CommentSerializer,
    CreateTaskSerializer,
    TaskListSerializer,
    TaskSerializer,
)
from apps.tasks.utils import (
    send_comment_email,
    send_task_assigned_email,
    send_task_completed_email,
)


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = (IsAuthenticated,)
    queryset = Task.objects.all()
    filter_backends = [DjangoFilterBackend, OrderingFilter, SearchFilter]
    filterset_fields = ['assigned_to', 'status', 'title']
    search_fields = ['title', 'description']

    def get_queryset(self):
        queryset = super().get_queryset()
        if not self.request.user.is_staff:
            queryset = queryset.filter(assigned_to=self.request.user)
        return queryset

    def get_serializer_class(self):
        if self.action == 'create':
            return CreateTaskSerializer
        elif self.action == 'list':
            return TaskListSerializer
        elif self.action == 'assign':
            return AssignTaskSerializer
        return TaskSerializer

    def perform_create(self, serializer):
        serializer.save(assigned_to=self.request.user)

    @action(detail=True, methods=['patch'], permission_classes=[IsAdminUser])
    def assign(self, request, pk=None):
        task = self.get_object()
        user_id = request.data.get('user_id')

        if not user_id:
            return Response(
                {'detail': 'user_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(id=user_id)
            task.assigned_to = user
            task.save()
            send_task_assigned_email(task)

            return Response({
                'detail': 'Task assigned successfully',
                'task_id': task.id,
                'assigned_to': user.get_full_name() or user.username
            })
        except User.DoesNotExist:
            return Response(
                {'detail': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['patch'], permission_classes=[IsAuthenticated])
    def complete(self, request, pk=None):
        task = self.get_object()

        if task.status == 'completed':
            return Response(
                {'detail': 'Task is already completed'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if task.status not in ['open', 'in_progress']:
            return Response(
                {'detail': 'Can only complete tasks with status "open" or "in_progress"'},
                status=status.HTTP_400_BAD_REQUEST
            )

        task.status = 'completed'
        task.save()
        send_task_completed_email(task)

        return Response({
            'detail': 'Task completed successfully',
            'task_id': task.id,
            'status': task.status
        })

class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = (IsAuthenticated,)
    filter_backends = [OrderingFilter]

    def get_queryset(self):
        task_pk = self.kwargs.get('task_pk')
        if not task_pk:
            return Comment.objects.none()

        return Comment.objects.filter(task_id=task_pk)

    def perform_create(self, serializer):
        task_pk = self.kwargs.get('task_pk')

        comment = serializer.save(
            task_id=task_pk,
            author=self.request.user
        )

        send_comment_email(comment)

        return comment
