from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.accounts.constants import SUPER_ADMIN_ONLY
from apps.accounts.decorators import role_required
from apps.accounts.models import CustomUser
from apps.files.models import FileUpload
from apps.leave.models import LeaveRequest
from apps.projects.models import Project
from apps.tasks.models import Task
from apps.wiki.models import Article


@login_required
@role_required(*SUPER_ADMIN_ONLY)
def admin_dashboard(request):
    total_employees = CustomUser.objects.filter(is_active_employee=True).count()
    total_projects = Project.objects.count()
    total_open_tasks = Task.objects.exclude(status=Task.Status.DONE).count()
    pending_leave = LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).count()
    total_articles = Article.objects.count()

    total_storage_bytes = sum(f.file_size for f in FileUpload.objects.all())
    total_storage_mb = round(total_storage_bytes / (1024 * 1024), 1)

    return render(request, "adminpanel/dashboard.html", {
        "total_employees": total_employees,
        "total_projects": total_projects,
        "total_open_tasks": total_open_tasks,
        "pending_leave": pending_leave,
        "total_articles": total_articles,
        "total_storage_mb": total_storage_mb,
    })