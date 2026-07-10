from django.conf import settings
from django.db import models


class Notification(models.Model):
    """
    Generic, reusable notification. Any app (Chat, Tasks, Leave, etc.)
    can create one of these via the notify() helper in utils.py,
    without needing to know anything about how notifications are
    displayed or stored.
    """

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    message = models.CharField(max_length=255)
    link = models.CharField(
        max_length=255,
        blank=True,
        help_text="Relative URL to navigate to when this notification is clicked, e.g. /tasks/42/",
    )
    icon = models.CharField(
        max_length=50,
        default="fa-solid fa-bell",
        help_text="Font Awesome icon class shown next to this notification.",
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read"]),
        ]

    def __str__(self):
        return f"To {self.recipient.username}: {self.message[:40]}"