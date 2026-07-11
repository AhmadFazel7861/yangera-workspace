from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class Notification(models.Model):
    """
    Generic notification, reusable by every feature in the platform.
    Uses Django's ContentType framework so a notification can point
    to ANY model (a Task, a ChatMessage, a LeaveRequest, etc.)
    without this app needing a foreign key to each one individually.
    """

    class Category(models.TextChoices):
        GENERAL = "GENERAL", "General"
        TASK = "TASK", "Task"
        CHAT = "CHAT", "Chat"
        PROJECT = "PROJECT", "Project"
        ATTENDANCE = "ATTENDANCE", "Attendance"
        LEAVE = "LEAVE", "Leave"
        ANNOUNCEMENT = "ANNOUNCEMENT", "Announcement"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.GENERAL)
    title = models.CharField(max_length=150)
    message = models.CharField(max_length=255, blank=True)
    link = models.CharField(
        max_length=255,
        blank=True,
        help_text="Relative URL to send the user to when they click this notification, e.g. /tasks/42/",
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    # Generic relation — optional. Lets a notification point at the
    # specific object it's about (a Task instance, a Message instance, etc.)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_object = GenericForeignKey("content_type", "object_id")

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read"]),
        ]

    def __str__(self):
        return f"{self.title} → {self.recipient.username}"