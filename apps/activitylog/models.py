from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class ActivityLog(models.Model):
    """
    A record of a notable, accountability-relevant action taken by a
    user — role changes, deactivations, approvals/rejections,
    deletions, settings changes. Deliberately NOT a log of every
    read/minor edit across the platform; only actions worth auditing.
    """

    class Action(models.TextChoices):
        CREATE = "CREATE", "Created"
        UPDATE = "UPDATE", "Updated"
        DELETE = "DELETE", "Deleted"
        APPROVE = "APPROVE", "Approved"
        REJECT = "REJECT", "Rejected"
        ROLE_CHANGE = "ROLE_CHANGE", "Role Changed"
        DEACTIVATE = "DEACTIVATE", "Deactivated"
        REACTIVATE = "REACTIVATE", "Reactivated"
        SETTINGS_CHANGE = "SETTINGS_CHANGE", "Settings Changed"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="activity_logs"
    )
    action = models.CharField(max_length=20, choices=Action.choices)
    description = models.CharField(max_length=255)

    # Generic relation to whatever object this action was performed on.
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    target_object = GenericForeignKey("content_type", "object_id")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["actor", "created_at"]),
            models.Index(fields=["action"]),
        ]

    def __str__(self):
        return f"{self.actor} — {self.get_action_display()} — {self.description}"