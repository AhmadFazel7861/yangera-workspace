from django.shortcuts import redirect
from django.urls import reverse


class ForcePasswordChangeMiddleware:
    """
    Redirects any logged-in user with must_change_password=True to the
    password-change page, no matter what URL they try to visit —
    except the password-change page itself, logout, and static/media files.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and getattr(request.user, "must_change_password", False):
            exempt_paths = [
                reverse("force_password_change"),
                reverse("logout"),
            ]
            is_static_or_media = request.path.startswith(("/static/", "/media/"))

            if request.path not in exempt_paths and not is_static_or_media:
                return redirect(reverse("force_password_change"))

        return self.get_response(request)