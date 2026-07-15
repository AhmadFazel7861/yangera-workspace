from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.constants import MANAGEMENT_ROLES
from apps.accounts.decorators import role_required
from apps.notifications.models import Notification
from apps.notifications.utils import create_notification

from .forms import LeaveRequestForm, LeaveReviewForm
from .models import LeaveBalance, LeaveRequest, LeaveType


@login_required
def my_leave(request):
    current_year = timezone.now().year
    balances = LeaveBalance.objects.filter(employee=request.user, year=current_year).select_related("leave_type")
    requests = LeaveRequest.objects.filter(employee=request.user).select_related("leave_type")

    return render(request, "leave/my_leave.html", {"balances": balances, "requests": requests})


@login_required
def request_leave(request):
    if request.method == "POST":
        form = LeaveRequestForm(request.POST)
        if form.is_valid():
            leave_request = form.save(commit=False)
            leave_request.employee = request.user

            # Balance check — warn, but don't hard-block, in case of unpaid/special circumstances.
            current_year = timezone.now().year
            balance = LeaveBalance.objects.filter(
                employee=request.user, leave_type=leave_request.leave_type, year=current_year
            ).first()

            if balance and leave_request.day_count > balance.remaining_days:
                messages.warning(
                    request,
                    f"Note: this request ({leave_request.day_count} days) exceeds your remaining "
                    f"{leave_request.leave_type.name} balance ({balance.remaining_days} days). "
                    f"It will still be submitted for review."
                )

            leave_request.save()

            # Notify all Admins/Super Admins/Managers so someone picks it up for approval.
            from apps.accounts.models import CustomUser
            approvers = CustomUser.objects.filter(role__in=MANAGEMENT_ROLES, is_active_employee=True)
            for approver in approvers:
                create_notification(
                    recipient=approver,
                    title="New leave request",
                    message=f"{request.user.get_full_name() or request.user.username} requested {leave_request.leave_type.name} leave",
                    category=Notification.Category.LEAVE,
                    link="/leave/approvals/",
                    related_object=leave_request,
                )

            messages.success(request, "Leave request submitted.")
            return redirect("my_leave")
    else:
        form = LeaveRequestForm()

    return render(request, "leave/request_leave.html", {"form": form})


@login_required
@role_required(*MANAGEMENT_ROLES)
def approval_queue(request):
    pending_requests = LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).select_related("employee", "leave_type")
    return render(request, "leave/approval_queue.html", {"pending_requests": pending_requests})


from apps.activitylog.models import ActivityLog
from apps.activitylog.utils import log_activity


@login_required
@role_required(*MANAGEMENT_ROLES)
def review_leave_request(request, request_id):
    leave_request = get_object_or_404(LeaveRequest, id=request_id, status=LeaveRequest.Status.PENDING)

    if request.method == "POST":
        form = LeaveReviewForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data["action"]
            leave_request.status = LeaveRequest.Status.APPROVED if action == "approve" else LeaveRequest.Status.REJECTED
            leave_request.reviewed_by = request.user
            leave_request.review_note = form.cleaned_data["review_note"]
            leave_request.reviewed_at = timezone.now()
            leave_request.save()

            log_activity(
                actor=request.user,
                action=ActivityLog.Action.APPROVE if action == "approve" else ActivityLog.Action.REJECT,
                description=f"{leave_request.get_status_display()} {leave_request.employee.username}'s {leave_request.leave_type.name} request",
                target_object=leave_request,
            )

            create_notification(
                recipient=leave_request.employee,
                title=f"Leave request {leave_request.get_status_display().lower()}",
                message=leave_request.review_note or f"{leave_request.leave_type.name} leave ({leave_request.start_date} to {leave_request.end_date})",
                category=Notification.Category.LEAVE,
                link="/leave/my/",
                related_object=leave_request,
            )

            messages.success(request, f"Leave request {leave_request.get_status_display().lower()}.")

    return redirect("approval_queue")


@login_required
def cancel_leave_request(request, request_id):
    leave_request = get_object_or_404(LeaveRequest, id=request_id, employee=request.user)

    if leave_request.status == LeaveRequest.Status.PENDING:
        leave_request.status = LeaveRequest.Status.CANCELLED
        leave_request.save()
        messages.success(request, "Leave request cancelled.")
    else:
        messages.error(request, "Only pending requests can be cancelled.")

    return redirect("my_leave")