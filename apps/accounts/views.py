from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.views import View

from .constants import ADMIN_ROLES, MANAGEMENT_ROLES
from .decorators import role_required
from .mixins import RoleRequiredMixin


@login_required
@role_required(*ADMIN_ROLES)
def admin_only_test_view(request):
    """Temporary view to test the role_required decorator. Remove later."""
    return render(
        request,
        "accounts/rbac_test.html",
        {"page_name": "Admin / Super Admin Only (function-based view)"},
    )


class ManagementOnlyTestView(RoleRequiredMixin, View):
    """Temporary view to test RoleRequiredMixin. Remove later."""

    allowed_roles = MANAGEMENT_ROLES

    def get(self, request):
        return render(
            request,
            "accounts/rbac_test.html",
            {"page_name": "Management Only (class-based view)"},
        )