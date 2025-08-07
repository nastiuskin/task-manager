from django.core.mail import send_mail


def send_task_assigned_email(task):
    user = task.assigned_to
    if user and user.email:
        send_mail(
            subject='Tasks Delivery',
            message=f'Hello, {user.get_full_name() or user.username}!\n\n'
                    f'You are assigned to a new task: "{task.title}".\n'
                    f'Description: {task.description}',
            from_email='anastasia.gaidarli@isa.utm.md',
            recipient_list=[user.email],
            )

def send_task_completed_email(task):
    user = task.assigned_to
    if user and user.email:
        send_mail(
            subject='Tasks Delivery',
            message=f'Hello, {user.get_full_name() or user.username}!\n\n'
                    f'Congrats! Your task "{task.title}" has been completed successfully.\n'
                    f'Description: {task.description}',
            from_email='anastasia.gaidarli@isa.utm.md',
            recipient_list=[user.email],
        )

def send_comment_email(comment):
    task = comment.task
    user = task.assigned_to
    if user and user.email:
        send_mail(
            subject='Tasks Delivery',
            message=f'Hello, {user.get_full_name() or user.username}!\n\n'
                    f'Someone left a comment on your task "{task.title}". Please, review it as soon as possible\n'
                    f'Description: {task.description}',
            from_email='anastasia.gaidarli@isa.utm.md',
            recipient_list=[user.email],
        )


