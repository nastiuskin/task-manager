from unittest.mock import patch

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.tasks.models import Comment, Status, Task, TimeLog
from apps.tasks.utils import (
    send_comment_email,
    send_task_assigned_email,
    send_task_completed_email,
)


class TaskViewSetTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="test-user", password="password")
        self.admin = User.objects.create_superuser(
            username="admin", password="password"
        )
        self.client: APIClient = APIClient()
        self.task = Task.objects.create(
            title="Test Task",
            description="Test",
            assigned_to=self.user,
            status=Status.OPEN,
        )

    def authenticate(self, user):
        token = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")

    def test_assign_task(self):
        self.authenticate(self.admin)
        url = reverse("task-assign", args=[self.task.id])
        response = self.client.patch(url, {"user_id": self.user.id}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.task.refresh_from_db()
        self.assertEqual(response.data["assigned_to"], self.user.username)

    def test_complete_task(self):
        self.authenticate(self.user)
        url = reverse("task-complete", args=[self.task.id])
        response = self.client.patch(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, Status.COMPLETED)

    def test_start_and_stop_timer(self):
        self.authenticate(self.user)
        start_url = reverse("task-start-timer", args=[self.task.id])
        stop_url = reverse("task-stop-timer", args=[self.task.id])

        start_resp = self.client.post(start_url)
        self.assertEqual(start_resp.status_code, status.HTTP_200_OK)
        self.assertIn("log", start_resp.data)

        stop_resp = self.client.post(stop_url)
        self.assertEqual(stop_resp.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(stop_resp.data["duration_minutes"], 0)

    def test_add_time_log(self):
        self.authenticate(self.user)
        url = reverse("task-add-time-log", args=[self.task.id])
        data = {"date": timezone.now().date(), "duration_minutes": 45}
        resp = self.client.post(url, data)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["duration_minutes"], 45)

    def test_time_logs_list(self):
        self.authenticate(self.user)
        url = reverse("task-time-logs", args=[self.task.id])
        TimeLog.objects.create(
            task=self.task,
            user=self.user,
            date=timezone.now().date(),
            duration_minutes=30,
        )
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(len(resp.data) > 0)

    def test_last_month_logged_time(self):
        self.authenticate(self.user)
        url = reverse("task-last-month-logged-time")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("total_logged_minutes", resp.data)

    def test_top_tasks_last_month(self):
        self.authenticate(self.user)
        url = reverse("task-top-tasks-last-month")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIsInstance(resp.data, list)

    def test_task_sts(self):
        Task.objects.create(
            title="Test Task",
            description="Test",
            assigned_to=self.user,
            status=Status.OPEN,
        )
        assert str(Task.objects.get(id=self.task.id)) == "Test Task"

    def test_timelog_str(self):
        user = User.objects.create(username="test-user-2")
        task = Task.objects.create(
            title="Test Task", description="Test", assigned_to=user, status=Status.OPEN
        )
        timelog = TimeLog.objects.create(task=task, user=user, duration_minutes=30)
        assert str(timelog) == f"{task} - {user.username} - 30"

    def test_comment_str(self):
        user = User.objects.create(username="test-user-3")
        task = Task.objects.create(
            title="Test Task", description="Test", assigned_to=user, status=Status.OPEN
        )
        comment = Comment.objects.create(
            task=task, author=user, description="Some long description"
        )
        assert str(comment) == "Some long description..."

    def test_utils_send_emails(self):
        user = User.objects.create(username="test-user4", email="test@example.com")
        task = Task.objects.create(
            title="Test Task", description="Test", assigned_to=user
        )

        with patch("apps.tasks.utils.send_mail") as send_mail_mock:
            send_task_assigned_email(task)
            send_task_completed_email(task)

            user2 = User.objects.create(
                username="commenter", email="commenter@example.com"
            )
            comment = Comment.objects.create(
                task=task, author=user2, description="test"
            )
            send_comment_email(comment)

            print(send_mail_mock.call_args_list)

            self.assertEqual(send_mail_mock.call_count, 3)


class CommentViewSetTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="test-user", password="password")
        self.client: APIClient = APIClient()
        self.client.force_login(user=self.user)
        self.task = Task.objects.create(
            title="Test Task", description="Test", assigned_to=self.user
        )

    def authenticate(self, user):
        token = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")

    def test_create_comment(self):
        self.authenticate(self.user)
        url = reverse("task-comments-list", kwargs={"task_pk": self.task.id})
        data = {"description": "New comment"}
        resp = self.client.post(url, data)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["description"], "New comment")

    def test_get_comments(self):
        self.authenticate(self.user)
        Comment.objects.create(
            task=self.task, author=self.user, description="Test comment"
        )
        url = reverse("task-comments-list", kwargs={"task_pk": self.task.id})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(len(resp.data) > 0)
