from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list(request):
    """Full page showing all of the logged-in user's notifications."""
    notifications = request.user.notifications.all()[:100]
    return render(request, "notifications/list.html", {"notifications": notifications})


@login_required
def notification_dropdown(request):
    """
    Returns the 8 most recent notifications as an HTML fragment,
    loaded via AJAX into the topbar dropdown — not a full page.
    """
    notifications = request.user.notifications.all()[:8]
    return render(request, "notifications/_dropdown_items.html", {"notifications": notifications})


@login_required
@require_POST
def mark_notification_read(request, notification_id):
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