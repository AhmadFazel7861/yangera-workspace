from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.accounts.constants import MANAGEMENT_ROLES
from apps.accounts.decorators import role_required
from apps.accounts.models import CustomUser

from .forms import DailyReportForm
from .models import DailyReport


@login_required
def submit_report(request):
    today = timezone.localdate()
    existing_report = DailyReport.objects.filter(employee=request.user, date=today).first()

    if request.method == "POST":
        form = DailyReportForm(request.POST, instance=existing_report, user=request.user)
        if form.is_valid():
            report = form.save(commit=False)
            report.employee = request.user
            report.date = today
            report.save()
            form.save_m2m()
            messages.success(request, "Daily report submitted." if not existing_report else "Daily report updated.")
            return redirect("my_reports")
    else:
        form = DailyReportForm(instance=existing_report, user=request.user)

    return render(request, "reports/submit_report.html", {"form": form, "existing_report": existing_report})


@login_required
def my_reports(request):
    reports = DailyReport.objects.filter(employee=request.user).prefetch_related("tasks_worked_on")
    return render(request, "reports/my_reports.html", {"reports": reports})


@login_required
@role_required(*MANAGEMENT_ROLES)
def team_digest(request):
    date_str = request.GET.get("date")
    selected_date = timezone.datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else timezone.localdate()

    reports = DailyReport.objects.filter(date=selected_date).select_related("employee").prefetch_related("tasks_worked_on")
    reported_employee_ids = reports.values_list("employee_id", flat=True)
    missing_employees = CustomUser.objects.filter(is_active_employee=True).exclude(id__in=reported_employee_ids)

    return render(request, "reports/team_digest.html", {
        "reports": reports,
        "missing_employees": missing_employees,
        "selected_date": selected_date,
    })