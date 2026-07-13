from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render

from apps.accounts.models import CustomUser
from apps.files.models import FileUpload
from apps.notes.models import Note
from apps.projects.models import Project
from apps.tasks.models import Task
from apps.wiki.models import Article


@login_required
def search_results(request):
    query = request.GET.get("q", "").strip()

    results = {
        "tasks": [],
        "projects": [],
        "articles": [],
        "files": [],
        "employees": [],
        "notes": [],
    }

    if query:
        # Tasks — only ones the user can reasonably see: assigned to them, created by
        # them, or (if management) everything. Mirrors the visibility rules from
        # Phase 14's task_list view, applied here for consistency.
        can_see_all_tasks = request.user.is_admin or request.user.is_super_admin or request.user.is_manager
        task_qs = Task.objects.filter(Q(title__icontains=query) | Q(description__icontains=query))
        if not can_see_all_tasks:
            task_qs = task_qs.filter(Q(assigned_to=request.user) | Q(created_by=request.user))
        results["tasks"] = task_qs.select_related("assigned_to")[:10]

        # Projects — only ones the user is a member/owner of, unless management.
        project_qs = Project.objects.filter(Q(name__icontains=query) | Q(description__icontains=query))
        if not (request.user.is_admin or request.user.is_super_admin):
            project_qs = project_qs.filter(Q(members=request.user) | Q(owner=request.user))
        results["projects"] = project_qs.distinct()[:10]

        # Wiki articles — published only, unless the user is management (who can see drafts too).
        article_qs = Article.objects.filter(Q(title__icontains=query) | Q(content__icontains=query))
        if not (request.user.is_admin or request.user.is_super_admin or request.user.is_manager):
            article_qs = article_qs.filter(is_published=True)
        results["articles"] = article_qs[:10]

        # Files — filtered through the same can_view() permission check used in Phase 13,
        # since folder-level visibility can't be expressed as a simple queryset filter alone.
        file_candidates = FileUpload.objects.filter(original_filename__icontains=query).select_related("folder")[:30]
        results["files"] = [f for f in file_candidates if f.can_view(request.user)][:10]

        # Employees — searchable by everyone, matches the existing Directory search behavior.
        results["employees"] = CustomUser.objects.filter(
            Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(username__icontains=query),
            is_active_employee=True,
        )[:10]

        # Notes — only the user's own + notes explicitly shared with them.
        note_qs = Note.objects.filter(Q(title__icontains=query) | Q(content__icontains=query))
        results["notes"] = (
            note_qs.filter(owner=request.user) | note_qs.filter(shared_with=request.user)
        ).distinct()[:10]

    total_count = sum(len(v) for v in results.values())

    return render(request, "search/search_results.html", {
        "query": query,
        "results": results,
        "total_count": total_count,
    })