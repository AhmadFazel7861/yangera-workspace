from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render
from django.utils import timezone

from apps.accounts.constants import ADMIN_ROLES
from apps.accounts.decorators import role_required
from apps.attendance.models import AttendanceRecord
from apps.leave.models import LeaveRequest
from apps.projects.models import Project
from apps.tasks.models import Task


@login_required
@role_required(*ADMIN_ROLES)
def analytics_dashboard(request):
    today = timezone.localdate()
    thirty_days_ago = today - timezone.timedelta(days=29)

    # --- Task completion trend: tasks completed per day, last 30 days ---
    completed_tasks = Task.objects.filter(
        status=Task.Status.DONE,
        completed_at__date__gte=thirty_days_ago,
        completed_at__date__lte=today,
    )
    completion_by_day = {}
    day = thirty_days_ago
    while day <= today:
        completion_by_day[day.isoformat()] = 0
        day += timezone.timedelta(days=1)
    for task in completed_tasks:
        key = task.completed_at.date().isoformat()
        if key in completion_by_day:
            completion_by_day[key] += 1

    # --- Attendance trend: how many employees clocked in per day, last 30 days ---
    attendance_records = AttendanceRecord.objects.filter(date__gte=thirty_days_ago, date__lte=today, clock_in__isnull=False)
    attendance_by_day = {}
    day = thirty_days_ago
    while day <= today:
        attendance_by_day[day.isoformat()] = 0
        day += timezone.timedelta(days=1)
    for record in attendance_records:
        key = record.date.isoformat()
        if key in attendance_by_day:
            attendance_by_day[key] += 1

    # --- Leave usage by type (approved requests only, all-time) ---
    leave_by_type = list(
        LeaveRequest.objects.filter(status=LeaveRequest.Status.APPROVED)
        .values("leave_type__name")
        .annotate(count=Count("id"))
        .order_by("-count")
    )

    # --- Project health: count by status ---
    project_status_breakdown = list(
        Project.objects.values("status").annotate(count=Count("id")).order_by("status")
    )

    # --- Task status breakdown, company-wide ---
    task_status_breakdown = list(
        Task.objects.values("status").annotate(count=Count("id")).order_by("status")
    )

    return render(request, "analytics/dashboard.html", {
        "completion_labels": list(completion_by_day.keys()),
        "completion_values": list(completion_by_day.values()),
        "attendance_labels": list(attendance_by_day.keys()),
        "attendance_values": list(attendance_by_day.values()),
        "leave_by_type": leave_by_type,
        "project_status_breakdown": project_status_breakdown,
        "task_status_breakdown": task_status_breakdown,
        "task_status_labels": dict(Task.Status.choices),
        "project_status_labels": dict(Project.Status.choices),
    })