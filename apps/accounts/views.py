from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views import View

from .constants import ADMIN_ROLES, MANAGEMENT_ROLES
from .decorators import role_required
from .forms import UserProfileForm, UserUpdateForm
from .mixins import RoleRequiredMixin


@login_required
def profile_view(request):
    """Read-only view of the logged-in user's own profile."""
    return render(request, "accounts/profile.html", {"profile_user": request.user})


@login_required
def profile_edit_view(request):
    """Edit the logged-in user's own profile (name, contact info, avatar, bio, etc.)."""
    user_form = UserUpdateForm(instance=request.user)
    profile_form = UserProfileForm(instance=request.user.profile)

    if request.method == "POST":
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=request.user.profile)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Your profile has been updated successfully.")
            return redirect("profile_view")

    return render(request, "accounts/profile_edit.html", {
        "user_form": user_form,
        "profile_form": profile_form,
    })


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