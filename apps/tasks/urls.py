from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers

from apps.tasks.views import CommentViewSet, TaskViewSet

router = DefaultRouter()
router.register(r"tasks", TaskViewSet, basename="task")

comments_router = routers.NestedDefaultRouter(router, r"tasks", lookup="task")
comments_router.register(r"comments", CommentViewSet, basename="task-comments")

urlpatterns = [
    path("", include(router.urls)),
    path("", include(comments_router.urls)),
]
