from django.urls import reverse

from apps.accounts.test_utils import BaseTestCase
from apps.notifications.models import Notification

from .models import Task


class TaskCreationFlowTests(BaseTestCase):

    def test_creating_task_and_assigning_sends_notification(self):
        creator = self.create_manager()
        assignee = self.create_employee()
        self.login_as(creator)

        response = self.client.post(reverse("task_create"), {
            "title": "Test task from view",
            "description": "",
            "assigned_to": assignee.id,
            "priority": Task.Priority.MEDIUM,
            "status": Task.Status.TODO,
        })

        self.assertEqual(response.status_code, 302)  # redirect after successful creation
        self.assertTrue(Task.objects.filter(title="Test task from view").exists())

        notification_exists = Notification.objects.filter(
            recipient=assignee, category=Notification.Category.TASK
        ).exists()
        self.assertTrue(notification_exists)

    def test_assigning_task_to_yourself_does_not_notify(self):
        creator = self.create_manager()
        self.login_as(creator)

        self.client.post(reverse("task_create"), {
            "title": "Self-assigned task",
            "description": "",
            "assigned_to": creator.id,
            "priority": Task.Priority.MEDIUM,
            "status": Task.Status.TODO,
        })

        notification_exists = Notification.objects.filter(
            recipient=creator, category=Notification.Category.TASK
        ).exists()
        self.assertFalse(notification_exists)