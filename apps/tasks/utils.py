from django.conf import settings
from django.core.mail import send_mail


def send_task_assigned_email(task):
    user = task.assigned_to
    if user and user.email:
        send_mail(
            subject='Task Assigned - Task Manager',
            message=f'Hello, {user.get_full_name() or user.username}!\n\n'
                    f'You have been assigned to a new task:\n\n'
                    f'Title: {task.title}\n'
                    f'Description: {task.description}\n'
                    f'Status: {task.get_status_display()}\n\n'
                    f'Please review and start working on this task.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )


def send_task_completed_email(task):
    user = task.assigned_to
    if user and user.email:
        send_mail(
            subject='Task Completed - Task Manager',
            message=f'Hello, {user.get_full_name() or user.username}!\n\n'
                    f'Congratulations! Your task has been completed successfully:\n\n'
                    f'Title: {task.title}\n'
                    f'Description: {task.description}\n\n'
                    f'Great job!',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )


def send_comment_email(comment):
    task = comment.task
    user = task.assigned_to

    if user and user.email and comment.author != user:
        send_mail(
            subject='New Comment on Your Task - Task Manager',
            message=f'Hello, {user.get_full_name() or user.username}!\n\n'
                    f'Someone left a comment on your task:\n\n'
                    f'Task: {task.title}\n'
                    f'Comment by: {comment.author.get_full_name() or comment.author.username}\n'
                    f'Comment: {comment.description}\n\n'
                    f'Please review the comment and take necessary action.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
