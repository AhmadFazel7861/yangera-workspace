import calendar

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.accounts.constants import MANAGEMENT_ROLES
from apps.accounts.decorators import role_required
from apps.accounts.models import CustomUser
from apps.branding.models import CompanySettings

from .models import AttendanceRecord


@login_required
def clock_in(request):
    today = timezone.localdate()
    now = timezone.localtime()

    record, created = AttendanceRecord.objects.get_or_create(employee=request.user, date=today)

    if record.clock_in:
        messages.info(request, "You've already clocked in today.")
    else:
        record.clock_in = now
        company_settings = CompanySettings.get_solo()
        record.is_late = now.time() > company_settings.work_start_time
        record.save()
        if record.is_late:
            messages.warning(request, f"Clocked in at {now.strftime('%I:%M %p')} — marked as late.")
        else:
            messages.success(request, f"Clocked in at {now.strftime('%I:%M %p')}.")

    return redirect(request.META.get("HTTP_REFERER", "dashboard_home"))


@login_required
def clock_out(request):
    today = timezone.localdate()
    now = timezone.localtime()

    try:
        record = AttendanceRecord.objects.get(employee=request.user, date=today)
    except AttendanceRecord.DoesNotExist:
        messages.error(request, "You haven't clocked in today.")
        return redirect(request.META.get("HTTP_REFERER", "dashboard_home"))

    if record.clock_out:
        messages.info(request, "You've already clocked out today.")
    elif not record.clock_in:
        messages.error(request, "You haven't clocked in today.")
    else:
        record.clock_out = now
        record.save()
        messages.success(request, f"Clocked out at {now.strftime('%I:%M %p')}. Hours worked: {record.hours_worked}")

    return redirect(request.META.get("HTTP_REFERER", "dashboard_home"))


@login_required
def my_attendance(request):
    year = int(request.GET.get("year", timezone.localdate().year))
    month = int(request.GET.get("month", timezone.localdate().month))

    records = AttendanceRecord.objects.filter(employee=request.user, date__year=year, date__month=month)
    records_by_day = {r.date.day: r for r in records}

    cal = calendar.Calendar(firstweekday=6)  # Sunday-first, common convention
    month_days = list(cal.itermonthdays(year, month))

    total_hours = sum((r.hours_worked or 0) for r in records)
    late_count = records.filter(is_late=True).count()

    return render(request, "attendance/my_attendance.html", {
        "year": year,
        "month": month,
        "month_name": calendar.month_name[month],
        "month_days": month_days,
        "records_by_day": records_by_day,
        "total_hours": total_hours,
        "late_count": late_count,
    })


@login_required
@role_required(*MANAGEMENT_ROLES)
def team_attendance_today(request):
    """Snapshot of who's clocked in, late, on leave, or absent today."""
    from apps.leave.models import LeaveRequest

    today = timezone.localdate()
    employees = CustomUser.objects.filter(is_active_employee=True)
    records_today = {r.employee_id: r for r in AttendanceRecord.objects.filter(date=today)}

    approved_leave_today = LeaveRequest.objects.filter(
        status=LeaveRequest.Status.APPROVED,
        start_date__lte=today,
        end_date__gte=today,
    ).values_list("employee_id", flat=True)

    rows = []
    for employee in employees:
        record = records_today.get(employee.id)
        on_leave = employee.id in approved_leave_today
        rows.append({"employee": employee, "record": record, "on_leave": on_leave})

    return render(request, "attendance/team_attendance.html", {"rows": rows, "today": today})


@login_required
def clock_status_json(request):
    """Small endpoint the dashboard polls to know whether to show Clock In or Clock Out."""
    today = timezone.localdate()
    try:
        record = AttendanceRecord.objects.get(employee=request.user, date=today)
        return JsonResponse({
            "clocked_in": record.clock_in is not None,
            "clocked_out": record.clock_out is not None,
        })
    except AttendanceRecord.DoesNotExist:
        return JsonResponse({"clocked_in": False, "clocked_out": False})