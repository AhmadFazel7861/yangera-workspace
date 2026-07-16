from django.core.exceptions import ValidationError
from django.db import models


class CompanySettings(models.Model):
    """
    Singleton model — there is only ever one row in this table,
    since this platform serves a single company (no multi-tenant
    support, per project scope).
    """

    company_name = models.CharField(max_length=100, default="Yangera Workspace")
    logo = models.ImageField(upload_to="branding/", blank=True, null=True)
    favicon = models.ImageField(upload_to="branding/", blank=True, null=True)
    primary_color = models.CharField(
        max_length=7,
        default="#4f46e5",
        help_text="Hex color code, e.g. #4f46e5",
    )
    work_start_time = models.TimeField(
    default="09:00",
    help_text="Employees clocking in after this time are flagged as late.",
    )
    timezone_name = models.CharField(
        max_length=50,
        default="UTC",
        help_text="e.g. Asia/Kabul, America/New_York, Europe/London",
    )
    session_timeout_minutes = models.PositiveIntegerField(
        default=30,
        help_text="Automatically log out inactive users after this many minutes.",
    )

    def save(self, *args, **kwargs):
        # Enforce singleton: always force pk=1, so there's never more than one row.
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # Prevent deletion — company settings should always exist.
        pass

    @classmethod
    def get_solo(cls):
        """Fetch the single settings row, creating it with defaults if missing."""
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def logo_url(self):
        if self.logo and hasattr(self.logo, "url"):
            return self.logo.url
        return None

    def __str__(self):
        return self.company_name