from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.db.models import Sum
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from apps.tasks.models import Comment, Status, Task, TimeLog
from apps.tasks.serializers import (
    AssignTaskSerializer,
    CommentSerializer,
    ManualTimeLogSerializer,
    TaskListSerializer,
    TaskSerializer,
    TimeLogSerializer,
)
from apps.tasks.utils import (
    send_comment_email,
    send_task_assigned_email,
    send_task_completed_email,
)
from config.settings import CACHE_TTL


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = (IsAuthenticated,)
    queryset = Task.objects.all()
    filter_backends = [DjangoFilterBackend, OrderingFilter, SearchFilter]
    filterset_fields = ["assigned_to", "status", "title"]
    search_fields = ["title", "description"]

    def get_queryset(self):
        queryset = super().get_queryset()
        if not self.request.user.is_staff:
            queryset = queryset.filter(assigned_to=self.request.user)

        if self.action == "list":
            queryset = queryset.annotate(
                total_duration_minutes=Sum("timelog__duration_minutes")
            )

        return queryset

    def get_serializer_class(self):
        action_serializers = {
            "list": TaskListSerializer,
            "assign": AssignTaskSerializer,
            "start_timer": TimeLogSerializer,
            "stop_timer": TimeLogSerializer,
            "add_time_log": ManualTimeLogSerializer,
        }
        return action_serializers.get(self.action, TaskSerializer)

    def perform_create(self, serializer):
        serializer.save(assigned_to=self.request.user)

    @action(detail=True, methods=["patch"], permission_classes=[IsAdminUser])
    def assign(self, request, pk=None):
        task = self.get_object()
        user_id = request.data.get("user_id")

        if not user_id:
            return Response(
                {"detail": "user_id is required"}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(id=user_id)
            task.assigned_to = user
            task.save()
            send_task_assigned_email(task)

            return Response(
                {
                    "detail": "Task assigned successfully",
                    "task_id": task.id,
                    "assigned_to": user.get_full_name() or user.username,
                }
            )
        except User.DoesNotExist:
            return Response(
                {"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=["patch"], permission_classes=[IsAuthenticated])
    def complete(self, request, pk=None):
        task = self.get_object()

        if task.status == "completed":
            return Response(
                {"detail": "Task is already completed"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if task.status not in ["open", "in_progress"]:
            return Response(
                {
                    "detail": 'Can only complete tasks with status "open" or "in_progress"'
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        task.status = "completed"
        task.save()
        send_task_completed_email(task)

        return Response(
            {
                "detail": "Task completed successfully",
                "task_id": task.id,
                "status": task.status,
            }
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def start_timer(self, request, pk=None):
        task = self.get_object()

        active_exists = TimeLog.objects.filter(
            task=task,
            user=request.user,
            stopped_at__isnull=True,
        ).exists()
        if active_exists:
            return Response(
                {"detail": "Timer is already running for this task"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        log = TimeLog.objects.create(
            task=task,
            user=request.user,
            date=timezone.now().date(),
            started_at=timezone.now(),
            duration_minutes=0,
        )

        if task.status != Status.COMPLETED:
            task.status = Status.IN_PROGRESS
            task.save(update_fields=["status"])

        return Response(
            {
                "detail": "Timer started successfully",
                "task_id": task.id,
                "log": TimeLogSerializer(log).data,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def stop_timer(self, request, pk=None):
        task = self.get_object()

        active_log = TimeLog.objects.filter(
            task=task,
            user=request.user,
            stopped_at__isnull=True,
        ).first()

        if not active_log:
            return Response(
                {"detail": "No active timer found for this task"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        active_log.stopped_at = timezone.now()

        duration_delta = active_log.stopped_at - active_log.started_at
        active_log.duration_minutes = int(duration_delta.total_seconds() // 60)
        active_log.save()

        if task.status == Status.IN_PROGRESS:
            task.status = Status.COMPLETED
            task.save(update_fields=["status"])

        return Response(
            {
                "detail": "Timer stopped successfully",
                "task_id": task.id,
                "duration_minutes": active_log.duration_minutes,
                "date": active_log.date,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def add_time_log(self, request, pk=None):
        task = self.get_object()
        serializer = ManualTimeLogSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        time_log = TimeLog.objects.create(
            task=task,
            user=request.user,
            date=serializer.validated_data["date"],
            duration_minutes=serializer.validated_data["duration_minutes"],
        )

        return Response(
            {
                "detail": "Time log added successfully",
                "task_id": task.id,
                "date": time_log.date,
                "duration_minutes": time_log.duration_minutes,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def time_logs(self, request, pk=None):
        task = self.get_object()
        logs = TimeLog.objects.filter(task=task)
        serializer = TimeLogSerializer(logs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def last_month_logged_time(self, request):
        user = request.user
        today = timezone.now().date()
        first_day_current_month = today.replace(day=1)
        last_month_end = first_day_current_month - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)

        total = (
            TimeLog.objects.filter(
                user=user,
                date__gte=last_month_start,
                date__lte=last_month_end,
            )
            .aggregate(total_minutes=Sum("duration_minutes"))
            .get("total_minutes")
            or 0
        )

        return Response(
            {
                "user": user.get_full_name() or user.username,
                "last_month_start": last_month_start,
                "last_month_end": last_month_end,
                "total_logged_minutes": total,
            }
        )

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def top_tasks_last_month(self, request):
        user_id = request.user.id
        cache_key = f"top_tasks_last_month_user_{user_id}"

        result = cache.get(cache_key)
        if result is not None:
            return Response(result, status=status.HTTP_200_OK)

        today = timezone.now().date()
        first_day_current_month = today.replace(day=1)
        last_month_end = first_day_current_month - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)

        tasks_with_time = (
            TimeLog.objects.filter(
                user_id=user_id, date__gte=last_month_start, date__lte=last_month_end
            )
            .values("task_id", "task__title")
            .annotate(total_time=Sum("duration_minutes"))
            .order_by("-total_time")[:20]
        )

        result = [
            {
                "task_id": t["task_id"],
                "title": t["task__title"],
                "total_logged_minutes": t["total_time"] or 0,
            }
            for t in tasks_with_time
        ]

        cache.set(cache_key, result, timeout=CACHE_TTL)

        return Response(result)


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = (IsAuthenticated,)
    filter_backends = [OrderingFilter]

    def get_queryset(self):
        task_pk = self.kwargs.get("task_pk")
        if not task_pk:
            return Comment.objects.none()

        return Comment.objects.filter(task_id=task_pk)

    def perform_create(self, serializer):
        task_pk = self.kwargs.get("task_pk")

        comment = serializer.save(task_id=task_pk, author=self.request.user)

        send_comment_email(comment)

        return comment
