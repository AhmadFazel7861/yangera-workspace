from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.utils import create_notification

from .forms import TaskCommentForm, TaskForm
from .models import Task


@login_required
def task_list(request):
    """
    Filterable task list. Defaults to 'My Tasks'. Admin/Manager/Super Admin
    can switch to 'All Tasks' to see the whole team's workload.
    """
    view_filter = request.GET.get("view", "mine")
    status_filter = request.GET.get("status", "")

    can_see_all = request.user.is_admin or request.user.is_super_admin or request.user.is_manager

    if view_filter == "all" and can_see_all:
        tasks = Task.objects.select_related("assigned_to", "created_by")
    else:
        tasks = Task.objects.filter(assigned_to=request.user).select_related("assigned_to", "created_by")
        view_filter = "mine"

    if status_filter:
        tasks = tasks.filter(status=status_filter)

    return render(request, "tasks/task_list.html", {
        "tasks": tasks,
        "view_filter": view_filter,
        "status_filter": status_filter,
        "status_choices": Task.Status.choices,
        "can_see_all": can_see_all,
        "today": timezone.now().date(),
    })


@login_required
def task_create(request):
    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.save()

            if task.assigned_to and task.assigned_to != request.user:
                create_notification(
                    recipient=task.assigned_to,
                    title="New task assigned to you",
                    message=task.title,
                    category=Notification.Category.TASK,
                    link=f"/tasks/{task.id}/",
                    related_object=task,
                )

            messages.success(request, f"Task '{task.title}' created.")
            return redirect("task_detail", task_id=task.id)
    else:
        initial = {"assigned_to": request.user.id}

        project_id = request.GET.get("project")
        if project_id:
            initial["project"] = project_id

        form = TaskForm(initial=initial)

    return render(request, "tasks/task_form.html", {"form": form, "mode": "create"})


@login_required
def task_detail(request, task_id):
    task = get_object_or_404(Task.objects.select_related("assigned_to", "created_by"), id=task_id)

    if request.method == "POST":
        comment_form = TaskCommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.task = task
            comment.author = request.user
            comment.save()

            # Notify the other party in the task (assignee or creator, whichever isn't the commenter).
            notify_target = task.assigned_to if task.assigned_to != request.user else task.created_by
            if notify_target and notify_target != request.user:
                create_notification(
                    recipient=notify_target,
                    title=f"New comment on '{task.title}'",
                    message=comment.body[:80],
                    category=Notification.Category.TASK,
                    link=f"/tasks/{task.id}/",
                    related_object=comment,
                )

            return redirect("task_detail", task_id=task.id)
    else:
        comment_form = TaskCommentForm()

    comments = task.comments.select_related("author")

    from apps.timetracker.models import TimeEntry
    user_has_running_timer_on_this_task = TimeEntry.objects.filter(
        task=task, employee=request.user, ended_at__isnull=True
    ).exists()

    return render(request, "tasks/task_detail.html", {
        "task": task,
        "comments": comments,
        "comment_form": comment_form,
        "status_choices": Task.Status.choices,
        "user_has_running_timer_on_this_task": user_has_running_timer_on_this_task,
    })


@login_required
def task_update(request, task_id):
    task = get_object_or_404(Task, id=task_id)

    if request.method == "POST":
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            previous_assignee = task.assigned_to
            updated_task = form.save()

            if updated_task.assigned_to and updated_task.assigned_to != previous_assignee:
                create_notification(
                    recipient=updated_task.assigned_to,
                    title="Task assigned to you",
                    message=updated_task.title,
                    category=Notification.Category.TASK,
                    link=f"/tasks/{updated_task.id}/",
                    related_object=updated_task,
                )

            messages.success(request, "Task updated.")
            return redirect("task_detail", task_id=task.id)
    else:
        form = TaskForm(instance=task)

    return render(request, "tasks/task_form.html", {"form": form, "mode": "edit", "task": task})


@login_required
def task_quick_status_update(request, task_id):
    """Quick status change from the task list or detail page, without opening the full edit form."""
    task = get_object_or_404(Task, id=task_id)
    new_status = request.POST.get("status")

    if new_status in dict(Task.Status.choices):
        task.status = new_status
        task.save()
        messages.success(request, f"Task marked as {task.get_status_display()}.")

    return redirect(request.META.get("HTTP_REFERER", "task_list"))


from apps.activitylog.models import ActivityLog
from apps.activitylog.utils import log_activity


@login_required
def task_delete(request, task_id):
    task = get_object_or_404(Task, id=task_id)

    can_delete = task.created_by_id == request.user.id or request.user.is_admin or request.user.is_super_admin
    if can_delete:
        task_title = task.title
        task.delete()
        log_activity(
            actor=request.user,
            action=ActivityLog.Action.DELETE,
            description=f"Deleted task '{task_title}'",
        )
        messages.success(request, "Task deleted.")
    else:
        messages.error(request, "You don't have permission to delete this task.")

    return redirect("task_list")

from django.http import JsonResponse


@login_required
def task_update_status_ajax(request, task_id):
    """
    AJAX-friendly status update, used by the Kanban board's drag-and-drop.
    Returns JSON instead of redirecting, since this is called via fetch(),
    not a normal form submission.
    """
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request method."}, status=405)

    task = get_object_or_404(Task, id=task_id)
    new_status = request.POST.get("status")

    if new_status not in dict(Task.Status.choices):
        return JsonResponse({"error": "Invalid status."}, status=400)

    task.status = new_status
    task.save()

    return JsonResponse({
        "success": True,
        "task_id": task.id,
        "new_status": task.status,
        "is_overdue": task.is_overdue(),
    })    

from django.db.models import Count

from apps.accounts.constants import MANAGEMENT_ROLES
from apps.accounts.decorators import role_required
from apps.accounts.models import CustomUser


@login_required
def my_workload(request):
    """Personal breakdown of the logged-in user's tasks by status."""
    tasks = Task.objects.filter(assigned_to=request.user)
    status_breakdown = list(tasks.values("status").annotate(count=Count("id")).order_by("status"))
    overdue_count = sum(1 for t in tasks if t.is_overdue())

    return render(request, "tasks/workload.html", {
        "mode": "personal",
        "status_breakdown": status_breakdown,
        "status_labels": dict(Task.Status.choices),
        "total_open": tasks.exclude(status=Task.Status.DONE).count(),
        "overdue_count": overdue_count,
    })


@login_required
@role_required(*MANAGEMENT_ROLES)
def team_workload(request):
    """Company-wide view: how many open tasks does each employee currently have."""
    employees = CustomUser.objects.filter(is_active_employee=True)
    workload = []
    for employee in employees:
        open_tasks = Task.objects.filter(assigned_to=employee).exclude(status=Task.Status.DONE)
        overdue = sum(1 for t in open_tasks if t.is_overdue())
        workload.append({
            "employee": employee,
            "open_count": open_tasks.count(),
            "overdue_count": overdue,
        })
    workload.sort(key=lambda x: x["open_count"], reverse=True)

    return render(request, "tasks/workload.html", {"mode": "team", "workload": workload})