from django.contrib.auth.models import AbstractUser
from django.db import models

from .validators import validate_avatar_extension, validate_avatar_size


class CustomUser(AbstractUser):
    """
    Custom user model for Yangera Workspace.
    Extends Django's built-in user with a role field, used across
    the entire platform to control access and permissions.
    """

    class Role(models.TextChoices):
        SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"
        ADMIN = "ADMIN", "Admin / HR"
        MANAGER = "MANAGER", "Manager"
        EMPLOYEE = "EMPLOYEE", "Employee"
        INTERN = "INTERN", "Intern"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
        help_text="Determines what this user can access across the platform.",
    )
    phone_number = models.CharField(max_length=20, blank=True)
    is_active_employee = models.BooleanField(
        default=True,
        help_text="Set to False when an employee leaves the company, instead of deleting their account.",
    )
    must_change_password = models.BooleanField(
        default=False,
        help_text="If True, user is forced to set a new password before accessing the platform.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_super_admin(self):
        return self.role == self.Role.SUPER_ADMIN

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_manager(self):
        return self.role == self.Role.MANAGER

    @property
    def is_employee(self):
        return self.role == self.Role.EMPLOYEE

    @property
    def is_intern(self):
        return self.role == self.Role.INTERN


def avatar_upload_path(instance, filename):
    """Store avatars under media/avatars/<user_id>/<filename>."""
    return f"avatars/{instance.user.id}/{filename}"


class UserProfile(models.Model):
    """
    Extended profile information for a CustomUser. Kept as a separate
    model (instead of adding fields directly to CustomUser) because
    CustomUser is queried on every request for auth purposes, while
    profile data is only needed on profile-related pages.
    """

    class Theme(models.TextChoices):
        LIGHT = "LIGHT", "Light"
        DARK = "DARK", "Dark"

    theme_preference = models.CharField(
        max_length=10,
        choices=Theme.choices,
        default=Theme.LIGHT,
    )

    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    avatar = models.ImageField(
        upload_to=avatar_upload_path,
        blank=True,
        null=True,
        validators=[validate_avatar_extension, validate_avatar_size],
        help_text="Profile picture. Max 3MB. JPG, PNG, or WEBP.",
    )
    bio = models.TextField(blank=True, max_length=500)
    job_title = models.CharField(max_length=100, blank=True)
    department = models.CharField(max_length=100, blank=True)
    date_of_birth = models.DateField(blank=True, null=True)
    address = models.CharField(max_length=255, blank=True)
    emergency_contact_name = models.CharField(max_length=100, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile of {self.user.username}"

    def avatar_url(self):
        """Returns the uploaded avatar URL, or a default placeholder if none exists."""
        if self.avatar and hasattr(self.avatar, "url"):
            return self.avatar.url
        return "/static/images/default-avatar.png"