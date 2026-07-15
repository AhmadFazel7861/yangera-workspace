from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.shortcuts import redirect, render

from apps.accounts.constants import SUPER_ADMIN_ONLY
from apps.accounts.decorators import role_required

from .forms import CompanySettingsForm
from .models import CompanySettings




@login_required
@require_POST
def toggle_theme(request):
    """
    Flips the logged-in user's theme preference between light and dark,
    saves it to their profile, and returns the new value as JSON.
    Called via a small fetch() request from theme-toggle.js.
    """
    profile = request.user.profile
    if profile.theme_preference == profile.Theme.DARK:
        profile.theme_preference = profile.Theme.LIGHT
    else:
        profile.theme_preference = profile.Theme.DARK
    profile.save(update_fields=["theme_preference"])

    return JsonResponse({"theme": profile.theme_preference})

from apps.activitylog.models import ActivityLog
from apps.activitylog.utils import log_activity


@login_required
@role_required(*SUPER_ADMIN_ONLY)
def company_settings_view(request):
    settings_obj = CompanySettings.get_solo()

    if request.method == "POST":
        form = CompanySettingsForm(request.POST, request.FILES, instance=settings_obj)
        if form.is_valid():
            form.save()
            log_activity(
                actor=request.user,
                action=ActivityLog.Action.SETTINGS_CHANGE,
                description="Updated company settings",
                target_object=settings_obj,
            )
            messages.success(request, "Company settings updated.")
            return redirect("company_settings")
    else:
        form = CompanySettingsForm(instance=settings_obj)

    return render(request, "adminpanel/company_settings.html", {"form": form})