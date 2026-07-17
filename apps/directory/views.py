from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.constants import ADMIN_ROLES
from apps.accounts.decorators import role_required
from apps.accounts.models import CustomUser

from .forms import EmployeeCreateForm, EmployeeUpdateForm
from apps.activitylog.models import ActivityLog
from apps.activitylog.utils import log_activity


@login_required
@role_required(*ADMIN_ROLES)
def employee_list(request):
    """Searchable, filterable list of all employees. Admin/Super Admin only."""
    employees = CustomUser.objects.select_related("profile").all().order_by("first_name", "username")

    search_query = request.GET.get("q", "").strip()
    role_filter = request.GET.get("role", "")

    if search_query:
        employees = employees.filter(
            Q(first_name__icontains=search_query)
            | Q(last_name__icontains=search_query)
            | Q(username__icontains=search_query)
            | Q(email__icontains=search_query)
        )

    if role_filter:
        employees = employees.filter(role=role_filter)

    return render(request, "directory/employee_list.html", {
        "employees": employees,
        "search_query": search_query,
        "role_filter": role_filter,
        "role_choices": CustomUser.Role.choices,
    })


@login_required
@role_required(*ADMIN_ROLES)
def employee_detail(request, user_id):
    """Read-only detail view of a single employee. Admin/Super Admin only."""
    employee = get_object_or_404(CustomUser.objects.select_related("profile"), id=user_id)
    return render(request, "directory/employee_detail.html", {"employee": employee})


@login_required
@role_required(*ADMIN_ROLES)
def employee_create(request):
    """Create a new employee account. Auto-generates a temp password and emails it."""
    if request.method == "POST":
        form = EmployeeCreateForm(request.POST)
        if form.is_valid():
            employee = form.save()    
            send_mail(
                subject="Welcome to Yangera Workspace — Your Login Details",
                message=(
                    f"Hello {employee.first_name or employee.username},\n\n"
                    f"An account has been created for you on Yangera Workspace.\n\n"
                    f"Username: {employee.username}\n"
                    f"Temporary Password: {employee._temp_password}\n\n"
                    f"You will be asked to set a new password when you first log in.\n\n"
                    f"Login here: http://127.0.0.1:8000/accounts/login/\n\n"
                    f"— Yangera Workspace"
                ),
                from_email=None,
                recipient_list=[employee.email] if employee.email else [],
            )

            messages.success(
                request,
                f"Employee '{employee.username}' created successfully. "
                f"Login instructions were sent to their email (check the console since we're using the dev email backend)."
            )
            return redirect("employee_detail", user_id=employee.id)
    else:
        form = EmployeeCreateForm()

    return render(request, "directory/employee_form.html", {"form": form, "mode": "create"})


@login_required
@role_required(*ADMIN_ROLES)
def employee_update(request, user_id):
    """Edit an existing employee's role, contact info, or active status."""
    employee = get_object_or_404(CustomUser, id=user_id)
    previous_role = employee.role

    if request.method == "POST":
        form = EmployeeUpdateForm(request.POST, instance=employee)
        if form.is_valid():
            updated_employee = form.save()

            updated_employee.profile.job_title = form.cleaned_data.get("job_title", "")
            updated_employee.profile.department = form.cleaned_data.get("department", "")
            updated_employee.profile.save()

            if updated_employee.role != previous_role:
                log_activity(
                    actor=request.user,
                    action=ActivityLog.Action.ROLE_CHANGE,
                    description=f"Changed '{updated_employee.username}' role from {previous_role} to {updated_employee.role}",
                    target_object=updated_employee,
                )

            messages.success(
                request,
                f"Employee '{updated_employee.username}' updated successfully."
            )
            return redirect("employee_detail", user_id=employee.id)
    else:
        form = EmployeeUpdateForm(
            instance=employee,
            initial={
                "job_title": employee.profile.job_title,
                "department": employee.profile.department,
            },
        )

    return render(
        request,
        "directory/employee_form.html",
        {
            "form": form,
            "mode": "edit",
            "employee": employee,
        },
    )

@login_required
@role_required(*ADMIN_ROLES)
def employee_toggle_active(request, user_id):
    employee = get_object_or_404(CustomUser, id=user_id)
    employee.is_active_employee = not employee.is_active_employee
    employee.is_active = employee.is_active_employee
    employee.save(update_fields=["is_active_employee", "is_active"])

    status = "reactivated" if employee.is_active_employee else "deactivated"

    if not employee.is_active_employee:
        from apps.leave.models import LeaveRequest
        LeaveRequest.objects.filter(employee=employee, status=LeaveRequest.Status.PENDING).update(
            status=LeaveRequest.Status.CANCELLED
        )

    log_activity(
        actor=request.user,
        action=ActivityLog.Action.REACTIVATE if employee.is_active_employee else ActivityLog.Action.DEACTIVATE,
        description=f"{status.capitalize()} employee '{employee.username}'",
        target_object=employee,
    )

    messages.success(request, f"Employee '{employee.username}' has been {status}.")
    return redirect("employee_detail", user_id=employee.id)