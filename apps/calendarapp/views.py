import calendar as cal_module
from collections import defaultdict

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.constants import ADMIN_ROLES
from apps.accounts.decorators import role_required
from apps.leave.models import LeaveRequest
from apps.projects.models import Project
from apps.tasks.models import Task

from .forms import CompanyEventForm
from .models import CompanyEvent


@login_required
def calendar_view(request):
    year = int(request.GET.get("year", timezone.localdate().year))
    month = int(request.GET.get("month", timezone.localdate().month))

    cal = cal_module.Calendar(firstweekday=6)
    month_days = list(cal.itermonthdays(year, month))

    events_by_day = defaultdict(list)

    # 1. Task due dates (only tasks assigned to the current user, to keep this personally relevant)
    tasks = Task.objects.filter(assigned_to=request.user, due_date__year=year, due_date__month=month)
    for task in tasks:
        events_by_day[task.due_date.day].append({
            "type": "task",
            "label": task.title,
            "url": f"/tasks/{task.id}/",
        })

    # 2. Approved leave (current user's own + everyone's, so a Manager sees team-wide leave here too)
    if request.user.is_admin or request.user.is_super_admin or request.user.is_manager:
        leave_qs = LeaveRequest.objects.filter(status=LeaveRequest.Status.APPROVED)
    else:
        leave_qs = LeaveRequest.objects.filter(status=LeaveRequest.Status.APPROVED, employee=request.user)

    for leave in leave_qs:
        current = max(leave.start_date, timezone.datetime(year, month, 1).date())
        last_day_of_month = cal_module.monthrange(year, month)[1]
        month_end = timezone.datetime(year, month, last_day_of_month).date()
        end = min(leave.end_date, month_end)
        day = current
        while day <= end:
            if day.year == year and day.month == month:
                label = f"{leave.employee.get_full_name() or leave.employee.username} — {leave.leave_type.name}"
                events_by_day[day.day].append({"type": "leave", "label": label, "url": "/leave/my/"})
            day += timezone.timedelta(days=1)

    # 3. Project start/end dates (only projects the user is a member of)
    projects = Project.objects.filter(members=request.user) | Project.objects.filter(owner=request.user)
    for project in projects.distinct():
        if project.start_date and project.start_date.year == year and project.start_date.month == month:
            events_by_day[project.start_date.day].append({
                "type": "project", "label": f"{project.name} starts", "url": f"/projects/{project.id}/",
            })
        if project.end_date and project.end_date.year == year and project.end_date.month == month:
            events_by_day[project.end_date.day].append({
                "type": "project", "label": f"{project.name} due", "url": f"/projects/{project.id}/",
            })

    # 4. Company-wide events
    company_events = CompanyEvent.objects.filter(date__year=year, date__month=month)
    for event in company_events:
        events_by_day[event.date.day].append({"type": "event", "label": event.title, "url": None})

    return render(request, "calendarapp/calendar_view.html", {
        "year": year,
        "month": month,
        "month_name": cal_module.month_name[month],
        "month_days": month_days,
        "events_by_day": dict(events_by_day),
        "today": timezone.localdate(),
    })


@login_required
@role_required(*ADMIN_ROLES)
def company_event_create(request):
    if request.method == "POST":
        form = CompanyEventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            messages.success(request, f"Event '{event.title}' added to the calendar.")
            return redirect("calendar_view")
    else:
        form = CompanyEventForm()

    return render(request, "calendarapp/event_form.html", {"form": form})


@login_required
@role_required(*ADMIN_ROLES)
def company_event_delete(request, event_id):
    event = get_object_or_404(CompanyEvent, id=event_id)
    event.delete()
    messages.success(request, "Event removed.")
    return redirect("calendar_view")