from django.conf import settings
from django.db import models
from django.utils import timezone


class AttendanceRecord(models.Model):
    """
    One row per employee per calendar date. Clock-in/out are actual
    timestamps; hours_worked is computed on save so we don't recalculate
    it every time a report queries this table.
    """

    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance_records")
    date = models.DateField(default=timezone.localdate)
    clock_in = models.DateTimeField(null=True, blank=True)
    clock_out = models.DateTimeField(null=True, blank=True)
    is_late = models.BooleanField(default=False)
    hours_worked = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["employee", "date"], name="unique_attendance_per_day")
        ]
        indexes = [
            models.Index(fields=["employee", "date"]),
        ]

    def __str__(self):
        return f"{self.employee} — {self.date}"

    def save(self, *args, **kwargs):
        if self.clock_in and self.clock_out:
            delta = self.clock_out - self.clock_in
            self.hours_worked = round(delta.total_seconds() / 3600, 2)
        super().save(*args, **kwargs)

    @property
    def is_clocked_in(self):
        return self.clock_in is not None and self.clock_out is None