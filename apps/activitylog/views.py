from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.accounts.constants import SUPER_ADMIN_ONLY
from apps.accounts.decorators import role_required

from .models import ActivityLog


@login_required
@role_required(*SUPER_ADMIN_ONLY)
def log_list(request):
    logs = ActivityLog.objects.select_related("actor", "content_type")

    action_filter = request.GET.get("action", "")
    if action_filter:
        logs = logs.filter(action=action_filter)

    return render(request, "activitylog/log_list.html", {
        "logs": logs[:200],
        "action_filter": action_filter,
        "action_choices": ActivityLog.Action.choices,
    })