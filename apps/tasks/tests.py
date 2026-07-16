from datetime import timedelta

from django.utils import timezone

from apps.accounts.test_utils import BaseTestCase

from .models import Task


class TaskModelTests(BaseTestCase):

    def test_task_is_overdue_when_past_due_date_and_not_done(self):
        employee = self.create_employee()
        task = Task.objects.create(
            title="Test task",
            assigned_to=employee,
            created_by=employee,
            due_date=timezone.now().date() - timedelta(days=1),
            status=Task.Status.TODO,
        )
        self.assertTrue(task.is_overdue())

    def test_task_is_not_overdue_when_done(self):
        employee = self.create_employee()
        task = Task.objects.create(
            title="Test task",
            assigned_to=employee,
            created_by=employee,
            due_date=timezone.now().date() - timedelta(days=1),
            status=Task.Status.DONE,
        )
        self.assertFalse(task.is_overdue())

    def test_task_is_not_overdue_when_due_date_in_future(self):
        employee = self.create_employee()
        task = Task.objects.create(
            title="Test task",
            assigned_to=employee,
            created_by=employee,
            due_date=timezone.now().date() + timedelta(days=5),
            status=Task.Status.TODO,
        )
        self.assertFalse(task.is_overdue())

    def test_completed_at_set_automatically_on_status_done(self):
        employee = self.create_employee()
        task = Task.objects.create(title="Test task", assigned_to=employee, created_by=employee)
        self.assertIsNone(task.completed_at)

        task.status = Task.Status.DONE
        task.save()
        self.assertIsNotNone(task.completed_at)

    def test_completed_at_cleared_when_status_moved_away_from_done(self):
        employee = self.create_employee()
        task = Task.objects.create(title="Test task", assigned_to=employee, created_by=employee, status=Task.Status.DONE)
        self.assertIsNotNone(task.completed_at)

        task.status = Task.Status.IN_PROGRESS
        task.save()
        self.assertIsNone(task.completed_at)