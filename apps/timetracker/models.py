from django.conf import settings
from django.db import models
from django.utils import timezone


class TimeEntry(models.Model):
    """
    A single timed work session on a Task. A running (unfinished)
    timer is simply a row where `ended_at` is still null. Only one
    active entry per user is allowed at a time — enforced in the view
    layer (starting a new timer auto-stops any previous one), not at
    the database level, since that kind of cross-row business rule
    isn't something a database constraint can express cleanly.
    """

    task = models.ForeignKey("tasks.Task", on_delete=models.CASCADE, related_name="time_entries")
    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="time_entries")
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-started_at"]
        indexes = [
            models.Index(fields=["employee", "started_at"]),
        ]

    def __str__(self):
        return f"{self.employee} on {self.task} — {self.started_at.date()}"

    @property
    def is_running(self):
        return self.ended_at is None

    @property
    def duration_seconds(self):
        end = self.ended_at or timezone.now()
        return (end - self.started_at).total_seconds()

    @property
    def duration_display(self):
        total_seconds = int(self.duration_seconds)
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours:
            return f"{hours}h {minutes}m"
        return f"{minutes}m {seconds}s"