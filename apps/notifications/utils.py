from .models import Notification


def notify(recipient, message, link="", icon="fa-solid fa-bell"):
    """
    Central helper for creating notifications. Any app can call this
    instead of interacting with the Notification model directly.

    Usage example (used later in Tasks, Chat, Leave, etc.):
        from apps.notifications.utils import notify
        notify(
            recipient=task.assigned_to,
            message=f"You were assigned to '{task.title}'",
            link=f"/tasks/{task.id}/",
            icon="fa-solid fa-list-check",
        )
    """
    return Notification.objects.create(
        recipient=recipient,
        message=message,
        link=link,
        icon=icon,
    )