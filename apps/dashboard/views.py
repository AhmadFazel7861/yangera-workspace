from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def dashboard_home(request):
    """
    Main landing page after login. Widgets shown here are placeholders
    for now — each will pull real data once its corresponding feature
    (Tasks, Projects, Attendance, etc.) is built in later phases.
    """
    context = {
        "show_management_widgets": request.user.is_admin or request.user.is_super_admin or request.user.is_manager,
    }
    return render(request, "dashboard/home.html", context)