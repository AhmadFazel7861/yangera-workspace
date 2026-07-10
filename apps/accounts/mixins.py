from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied


class RoleRequiredMixin(LoginRequiredMixin):
    """
    Restricts a class-based view to users whose `role` is in
    `allowed_roles`. Combine with Django's generic views (ListView,
    DetailView, CreateView, etc.) by setting `allowed_roles` on the class.

    Usage:
        class ProjectCreateView(RoleRequiredMixin, CreateView):
            allowed_roles = MANAGEMENT_ROLES
            ...
    """

    allowed_roles = []

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if self.allowed_roles and request.user.role not in self.allowed_roles:
            raise PermissionDenied(
                "You do not have permission to access this page."
            )

        return super().dispatch(request, *args, **kwargs)