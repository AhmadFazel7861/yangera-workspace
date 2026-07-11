from .models import Notification


def create_notification(recipient, title, message="", category=Notification.Category.GENERAL, link="", related_object=None):
    """
    Convenience function for any app to create a notification, without
    needing to import ContentType or know the Notification model's
    internals directly.

    Usage from any future app, e.g. Tasks:
        create_notification(
            recipient=task.assigned_to,
            title="New task assigned to you",
            message=task.title,
            category=Notification.Category.TASK,
            link=f"/tasks/{task.id}/",
            related_object=task,
        )
    """
    notification = Notification(
        recipient=recipient,
        title=title,
        message=message,
        category=category,
        link=link,
    )

    if related_object is not None:
        notification.content_object = related_object

    notification.save()
    return notification