from django.conf import settings
from django.db import models
from django.utils import timezone


class DailyReport(models.Model):
    """
    One lightweight end-of-day check-in per employee per date. Not a
    timesheet (Phase 31 handles precise time tracking) — just a short
    free-text summary of what was worked on, optionally linked to
    specific Tasks.
    """

    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="daily_reports")
    date = models.DateField(default=timezone.localdate)
    summary = models.TextField(max_length=2000)
    blockers = models.TextField(max_length=1000, blank=True, help_text="Anything blocking your progress (optional).")
    tasks_worked_on = models.ManyToManyField("tasks.Task", blank=True, related_name="daily_reports")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["employee", "date"], name="unique_report_per_employee_per_day")
        ]

    def __str__(self):
        return f"{self.employee} — {self.date}"