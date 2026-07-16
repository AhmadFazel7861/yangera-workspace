from collections import defaultdict

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.tasks.models import Task

from .models import TimeEntry


def _stop_any_running_timer(user):
    """Stops whatever timer (if any) the user currently has running.
    Called automatically whenever a new timer is started, since only
    one active timer per user makes sense."""
    running = TimeEntry.objects.filter(employee=user, ended_at__isnull=True).first()
    if running:
        running.ended_at = timezone.now()
        running.save(update_fields=["ended_at"])
    return running


@login_required
def start_timer(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    _stop_any_running_timer(request.user)

    TimeEntry.objects.create(task=task, employee=request.user)
    messages.success(request, f"Timer started for '{task.title}'.")
    return redirect("task_detail", task_id=task.id)


@login_required
def stop_timer(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    entry = TimeEntry.objects.filter(task=task, employee=request.user, ended_at__isnull=True).first()

    if entry:
        entry.ended_at = timezone.now()
        entry.save(update_fields=["ended_at"])
        messages.success(request, f"Timer stopped. Logged {entry.duration_display} on '{task.title}'.")
    else:
        messages.error(request, "No running timer found for this task.")

    return redirect("task_detail", task_id=task.id)


@login_required
def current_timer_status(request):
    """Small JSON endpoint the topbar widget polls to show a running timer indicator anywhere in the app."""
    entry = TimeEntry.objects.filter(employee=request.user, ended_at__isnull=True).select_related("task").first()
    if entry:
        return JsonResponse({
            "running": True,
            "task_title": entry.task.title,
            "task_id": entry.task.id,
            "started_at": entry.started_at.isoformat(),
        })
    return JsonResponse({"running": False})


@login_required
def my_time_log(request):
    entries = TimeEntry.objects.filter(employee=request.user, ended_at__isnull=False).select_related("task")

    entries_by_day = defaultdict(list)
    for entry in entries:
        entries_by_day[entry.started_at.date()].append(entry)

    def format_duration(total_seconds):
        hours, remainder = divmod(int(total_seconds), 3600)
        minutes, _ = divmod(remainder, 60)
        return f"{hours}h {minutes}m" if hours else f"{minutes}m"

    daily_totals_display = {
        day: format_duration(sum(e.duration_seconds for e in day_entries))
        for day, day_entries in entries_by_day.items()
    }

    week_start = timezone.localdate() - timezone.timedelta(days=timezone.localdate().weekday())
    week_total_seconds = sum(
        e.duration_seconds for e in entries if e.started_at.date() >= week_start
    )

    return render(request, "timetracker/my_time_log.html", {
        "entries_by_day": dict(sorted(entries_by_day.items(), reverse=True)),
        "daily_totals": daily_totals_display,
        "week_total_hours": round(week_total_seconds / 3600, 1),
    })