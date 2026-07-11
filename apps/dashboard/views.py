from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.projects.models import Project
from apps.tasks.models import Task


@login_required
def dashboard_home(request):
    my_tasks_count = Task.objects.filter(assigned_to=request.user).exclude(status=Task.Status.DONE).count()
    active_projects_count = Project.objects.filter(status=Project.Status.ACTIVE).count()

    context = {
        "show_management_widgets": request.user.is_admin or request.user.is_super_admin or request.user.is_manager,
        "my_tasks_count": my_tasks_count,
        "active_projects_count": active_projects_count,
    }
    return render(request, "dashboard/home.html", context)