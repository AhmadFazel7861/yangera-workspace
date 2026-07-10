from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views import View

from .constants import ADMIN_ROLES, MANAGEMENT_ROLES
from .decorators import role_required
from .forms import UserProfileForm, UserUpdateForm
from .mixins import RoleRequiredMixin
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import SetPasswordForm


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

@login_required
def force_password_change_view(request):
    """
    Shown to any user with must_change_password=True (new employees
    created via the Directory). They cannot access anything else
    until they set their own password — enforced by the middleware below.
    """
    if request.method == "POST":
        form = SetPasswordForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            user.must_change_password = False
            user.save(update_fields=["must_change_password"])
            update_session_auth_hash(request, user)  # keeps them logged in after password change
            messages.success(request, "Your password has been set successfully.")
            return redirect("dashboard_home")
    else:
        form = SetPasswordForm(request.user)

    return render(request, "registration/force_password_change.html", {"form": form})