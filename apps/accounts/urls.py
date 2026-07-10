from django.urls import path
from django.contrib.auth import views as auth_views

from . import views

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),

    path("password-reset/", auth_views.PasswordResetView.as_view(
        template_name="registration/password_reset_form.html",
        email_template_name="registration/password_reset_email.html",
        subject_template_name="registration/password_reset_subject.txt",
    ), name="password_reset"),

    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(
        template_name="registration/password_reset_done.html",
    ), name="password_reset_done"),

    path("password-reset-confirm/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="registration/password_reset_confirm.html",
    ), name="password_reset_confirm"),

    path("password-reset-complete/", auth_views.PasswordResetCompleteView.as_view(
        template_name="registration/password_reset_complete.html",
    ), name="password_reset_complete"),

    path("profile/", views.profile_view, name="profile_view"),
    path("profile/edit/", views.profile_edit_view, name="profile_edit"),

    # Temporary RBAC test views — remove once real protected pages exist (Phase 7+)
    path("test/admin-only/", views.admin_only_test_view, name="test_admin_only"),
    path("test/management-only/", views.ManagementOnlyTestView.as_view(), name="test_management_only"),
    path("force-password-change/", views.force_password_change_view, name="force_password_change"),
]