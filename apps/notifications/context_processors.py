def notifications_context(request):
    """
    Makes the unread notification count available in every template,
    so the bell badge can render on every page without each view
    needing to calculate it manually.
    """
    if request.user.is_authenticated:
        unread_count = request.user.notifications.filter(is_read=False).count()
    else:
        unread_count = 0

    return {"unread_notifications_count": unread_count}