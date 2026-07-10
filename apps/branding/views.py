from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST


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