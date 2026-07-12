from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from apps.attendance.models import AttendanceRecord
from apps.chat.models import Conversation, GroupChatMembership
from apps.leave.models import LeaveBalance
from apps.projects.models import Project
from apps.reports.models import DailyReport
from apps.tasks.models import Task


@login_required
def dashboard_home(request):
    my_tasks_count = Task.objects.filter(assigned_to=request.user).exclude(status=Task.Status.DONE).count()
    active_projects_count = Project.objects.filter(status=Project.Status.ACTIVE).count()

    today = timezone.localdate()
    today_attendance = AttendanceRecord.objects.filter(employee=request.user, date=today).first()

    conversations = Conversation.objects.filter(participant_one=request.user) | Conversation.objects.filter(participant_two=request.user)
    unread_private = sum(c.unread_count_for(request.user) for c in conversations.distinct())

    unread_group = 0
    memberships = GroupChatMembership.objects.filter(user=request.user).select_related("group")
    for membership in memberships:
        unread_group += membership.group.messages.filter(created_at__gt=membership.last_read_at).exclude(sender=request.user).count()

    unread_messages_count = unread_private + unread_group

    total_leave_remaining = sum(
        b.remaining_days for b in LeaveBalance.objects.filter(employee=request.user, year=timezone.now().year)
    )

    now = timezone.localtime()
    report_submitted_today = DailyReport.objects.filter(employee=request.user, date=today).exists()
    show_report_reminder = not report_submitted_today and now.hour >= 16  # after 4 PM local time

    context = {
        "show_management_widgets": request.user.is_admin or request.user.is_super_admin or request.user.is_manager,
        "my_tasks_count": my_tasks_count,
        "active_projects_count": active_projects_count,
        "today_attendance": today_attendance,
        "unread_messages_count": unread_messages_count,
        "total_leave_remaining": total_leave_remaining,
        "show_report_reminder": show_report_reminder,
    }
    return render(request, "dashboard/home.html", context)