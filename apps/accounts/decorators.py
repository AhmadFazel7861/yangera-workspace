from functools import wraps
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def role_required(*allowed_roles):
    """
    Restricts a function-based view to users whose `role` is in
    `allowed_roles`. Unauthenticated users are redirected to login.
    Authenticated users with the wrong role get a 403 Forbidden.

    Usage:
        @role_required(*ADMIN_ROLES)
        def my_view(request):
            ...
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())

            if request.user.role not in allowed_roles:
                raise PermissionDenied(
                    "You do not have permission to access this page."
                )

            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator