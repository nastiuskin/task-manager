from django.urls import path

from apps.tasks.views import TaskListView, TaskItemView, AssignTaskView, CompleteTaskView, CommentListView

urlpatterns = [
    path("", TaskListView.as_view(), name="task-list"),
    path("/<int:pk>", TaskItemView.as_view(), name="task-item"),
    path("/<int:pk>/assign", AssignTaskView.as_view(), name="assign-task"),
    path("/<int:pk>/complete", CompleteTaskView.as_view(), name="complete-task"),

    path("/<int:pk>/comments", CommentListView.as_view(), name="comments-list"),
]