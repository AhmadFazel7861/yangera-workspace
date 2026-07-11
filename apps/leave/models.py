from django.conf import settings
from django.db import models
from django.utils import timezone


class LeaveType(models.Model):
    """Admin-configurable leave categories — e.g. Annual, Sick, Unpaid.
    Kept as a lookup table so new types can be added without a code change."""

    name = models.CharField(max_length=50, unique=True)
    default_annual_days = models.PositiveIntegerField(
        default=0,
        help_text="Default number of days allocated per employee per year for this leave type.",
    )
    requires_approval = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class LeaveBalance(models.Model):
    """
    How many days a specific employee has for a specific leave type in
    a specific year. `used_days` is NOT stored directly — it's always
    derived from approved LeaveRequests, so it can never drift out of
    sync with actual approved leave (see `used_days` property below).
    """

    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="leave_balances")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE, related_name="balances")
    year = models.PositiveIntegerField(default=timezone.now().year)
    allocated_days = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["employee", "leave_type", "year"], name="unique_balance_per_employee_type_year")
        ]

    def __str__(self):
        return f"{self.employee} — {self.leave_type} ({self.year})"

    @property
    def used_days(self):
        approved = self.employee.leave_requests.filter(
            leave_type=self.leave_type,
            status=LeaveRequest.Status.APPROVED,
            start_date__year=self.year,
        )
        return sum((r.end_date - r.start_date).days + 1 for r in approved)

    @property
    def remaining_days(self):
        return self.allocated_days - self.used_days


class LeaveRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="leave_requests")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE, related_name="requests")
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(max_length=500, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_leave_requests"
    )
    review_note = models.CharField(max_length=255, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["employee", "status"]),
        ]

    def __str__(self):
        return f"{self.employee} — {self.leave_type} ({self.start_date} to {self.end_date})"

    @property
    def day_count(self):
        return (self.end_date - self.start_date).days + 1

    def covers_date(self, date):
        return self.start_date <= date <= self.end_date