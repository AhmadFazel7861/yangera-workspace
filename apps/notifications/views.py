from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list(request):
    """Full-page view of all notifications, not just the dropdown's most recent 20."""
    notifications = Notification.objects.filter(recipient=request.user).select_related("content_type")
    return render(request, "notifications/list.html", {"notifications": notifications})


@login_required
def notification_dropdown(request):
    notifications = Notification.objects.filter(recipient=request.user).select_related("content_type")[:20]
    return render(request, "notifications/_dropdown.html", {"notifications": notifications})


@login_required
def notification_redirect(request, notification_id):
    """Marks a single notification as read, then redirects to its link (if any)."""
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    notification.is_read = True
    notification.save(update_fields=["is_read"])

    if notification.link:
        return redirect(notification.link)
    return redirect("notification_list")


@login_required
@require_POST
def mark_all_read(request):
    """Marks every unread notification for this user as read. Called via AJAX."""
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return JsonResponse({"status": "ok"})


@login_required
@require_POST
def clear_all_notifications(request):
    """Permanently deletes all notifications for this user. Called via AJAX."""
    request.user.notifications.all().delete()
    return JsonResponse({"status": "ok"})


@login_required
def unread_count(request):
    """Lightweight endpoint polled globally to detect new notifications
    (of any kind — chat, tasks, leave, etc.) so a sound can be played
    no matter what page the user is currently on."""
    count = request.user.notifications.filter(is_read=False).count()
    return JsonResponse({"count": count})