import random
from datetime import UTC

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from faker import Faker

from apps.tasks.models import Task, TimeLog

fake = Faker()


class Command(BaseCommand):
    help = "Generate 25,000 random tasks and 50,000 random time logs"

    def handle(self, *args, **kwargs):
        users = list(User.objects.all())
        if not users:
            for _ in range(10):
                User.objects.create_user(
                    username=fake.user_name(), email=fake.email(), password="test1234"
                )
            users = list(User.objects.all())

        tasks = []
        for _ in range(25000):
            task = Task(
                title=fake.sentence(nb_words=6),
                description=fake.text(max_nb_chars=200),
                status=random.choice(["todo", "in_progress", "done"]),
                assigned_to=random.choice(users),
            )
            tasks.append(task)

        Task.objects.bulk_create(tasks, batch_size=1000)
        self.stdout.write(self.style.SUCCESS("25,000 tasks created."))

        tasks = list(Task.objects.all())
        timelogs = []
        for _ in range(50000):
            log = TimeLog(
                task=random.choice(tasks),
                user=random.choice(users),
                started_at=fake.date_time_between(
                    start_date="-30d", end_date="now", tzinfo=UTC
                ),
                stopped_at=fake.date_time_between(
                    start_date="now", end_date="+30d", tzinfo=UTC
                ),
            )
            timelogs.append(log)

        TimeLog.objects.bulk_create(timelogs, batch_size=1000)
        self.stdout.write(self.style.SUCCESS("50,000 time logs created."))
