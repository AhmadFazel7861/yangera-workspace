from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.constants import MANAGEMENT_ROLES
from apps.accounts.decorators import role_required
from apps.accounts.models import CustomUser
from apps.notifications.models import Notification
from apps.notifications.utils import create_notification

from .forms import ProjectForm
from .models import Project


@login_required
def project_list(request):
    if request.user.is_admin or request.user.is_super_admin or request.user.is_manager:
        projects = Project.objects.prefetch_related("tasks", "members")
    else:
        projects = Project.objects.filter(members=request.user) | Project.objects.filter(owner=request.user)
        projects = projects.distinct().prefetch_related("tasks", "members")

    return render(request, "projects/project_list.html", {"projects": projects})


@login_required
@role_required(*MANAGEMENT_ROLES)
def project_create(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            form.save_m2m()

            for member in project.members.all():
                if member != request.user:
                    create_notification(
                        recipient=member,
                        title="Added to a new project",
                        message=project.name,
                        category=Notification.Category.PROJECT,
                        link=f"/projects/{project.id}/",
                        related_object=project,
                    )

            messages.success(request, f"Project '{project.name}' created.")
            return redirect("project_detail", project_id=project.id)
    else:
        form = ProjectForm()

    return render(request, "projects/project_form.html", {"form": form, "mode": "create"})


@login_required
def project_detail(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if not project.is_member(request.user) and not (request.user.is_admin or request.user.is_super_admin):
        messages.error(request, "You don't have access to this project.")
        return redirect("project_list")

    tasks = project.tasks.select_related("assigned_to")

    return render(request, "projects/project_detail.html", {"project": project, "tasks": tasks})


@login_required
@role_required(*MANAGEMENT_ROLES)
def project_update(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            previous_members = set(project.members.all())
            form.save()
            new_members = set(project.members.all()) - previous_members

            for member in new_members:
                if member != request.user:
                    create_notification(
                        recipient=member,
                        title="Added to a project",
                        message=project.name,
                        category=Notification.Category.PROJECT,
                        link=f"/projects/{project.id}/",
                        related_object=project,
                    )

            messages.success(request, "Project updated.")
            return redirect("project_detail", project_id=project.id)
    else:
        form = ProjectForm(instance=project)

    return render(request, "projects/project_form.html", {"form": form, "mode": "edit", "project": project})

from apps.tasks.models import Task


@login_required
def project_kanban(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if not project.is_member(request.user) and not (request.user.is_admin or request.user.is_super_admin):
        messages.error(request, "You don't have access to this project.")
        return redirect("project_list")

    tasks = project.tasks.select_related("assigned_to")

    columns = []
    for status_value, status_label in Task.Status.choices:
        columns.append({
            "status": status_value,
            "label": status_label,
            "tasks": tasks.filter(status=status_value),
        })

    return render(request, "projects/project_kanban.html", {"project": project, "columns": columns})

from django.db.models import Count

from apps.tasks.models import Task


@login_required
def project_progress(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if not project.is_member(request.user) and not (request.user.is_admin or request.user.is_super_admin):
        messages.error(request, "You don't have access to this project.")
        return redirect("project_list")

    tasks = project.tasks.all()

    status_breakdown = list(
        tasks.values("status").annotate(count=Count("id")).order_by("status")
    )
    priority_breakdown = list(
        tasks.values("priority").annotate(count=Count("id")).order_by("priority")
    )

    # Per-member open task counts within this project — spot who's carrying the load.
    member_workload = []
    for member in project.members.all():
        open_count = tasks.filter(assigned_to=member).exclude(status=Task.Status.DONE).count()
        member_workload.append({"member": member, "open_tasks": open_count})
    member_workload.sort(key=lambda x: x["open_tasks"], reverse=True)

    overdue_count = sum(1 for t in tasks if t.is_overdue())

    return render(request, "projects/project_progress.html", {
        "project": project,
        "status_breakdown": status_breakdown,
        "priority_breakdown": priority_breakdown,
        "member_workload": member_workload,
        "overdue_count": overdue_count,
        "status_labels": dict(Task.Status.choices),
        "priority_labels": dict(Task.Priority.choices),
    })    

from apps.activitylog.models import ActivityLog
from apps.activitylog.utils import log_activity


@login_required
@role_required(*MANAGEMENT_ROLES)
def project_delete(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    project_name = project.name

    log_activity(
        actor=request.user,
        action=ActivityLog.Action.DELETE,
        description=f"Deleted project '{project_name}'",
    )

    project.delete()
    messages.success(request, f"Project '{project_name}' deleted.")
    return redirect("project_list")