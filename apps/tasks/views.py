from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status
from rest_framework.generics import ListCreateAPIView, RetrieveAPIView, UpdateAPIView, GenericAPIView, DestroyAPIView
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.response import Response

from apps.common.helpers import EmptySerializer
from apps.tasks.models import Task, Comment
from apps.tasks.serializers import CreateTaskSerializer, TaskSerializer, TaskListSerializer, AssignTaskSerializer, \
    CommentSerializer

from apps.tasks.utils import send_task_assigned_email, send_task_completed_email, send_comment_email


class TaskListView(ListCreateAPIView):
    permission_classes = (AllowAny,)
    queryset = Task.objects.all()

    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['assigned_to', 'status', 'title']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CreateTaskSerializer
        return TaskListSerializer

    def perform_create(self, serializer):
        serializer.save(assigned_to=self.request.user)


class TaskItemView(RetrieveAPIView, DestroyAPIView):
    serializer_class = TaskSerializer
    permission_classes = (AllowAny,)
    queryset = Task.objects.all()


class AssignTaskView(UpdateAPIView):
    serializer_class = AssignTaskSerializer
    permission_classes = (IsAdminUser,)
    queryset = Task.objects.all()

    def perform_update(self, serializer):
        task = serializer.save()
        assigned_to = task.assigned_to
        send_task_assigned_email(task)


class CompleteTaskView(GenericAPIView):
    serializer_class = EmptySerializer
    def patch(self, request, pk):
        task = Task.objects.get(pk=pk)
        task.status = 'completed'
        task.save()
        send_task_completed_email(task)
        return Response({'detail': 'Task completed successfully'}, status=status.HTTP_200_OK)


class CommentListView(ListCreateAPIView):
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer

    def get_queryset(self):
        task_id = self.kwargs['pk']
        return Comment.objects.filter(task_id=task_id)

    def perform_create(self, serializer):
        task_id = self.kwargs['pk']
        serializer.save(task_id=task_id)

        task = Task.objects.get(pk=task_id)
        send_comment_email(task)