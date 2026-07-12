from django.conf import settings
from django.db import models


class ReviewCycle(models.Model):
    """A defined review period, e.g. 'Q3 2026'. Created by Admin/Super Admin."""

    name = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return self.name


class PerformanceReview(models.Model):
    """
    One review, written by a manager/reviewer, for one employee,
    within one cycle. Rating criteria are fixed fields (1-5 each)
    rather than a fully generic rubric — matches this project's
    scope, avoids overengineering a feature not called for.
    """

    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    cycle = models.ForeignKey(ReviewCycle, on_delete=models.CASCADE, related_name="reviews")
    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_received")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="reviews_given")

    quality_of_work = models.PositiveSmallIntegerField(choices=RATING_CHOICES)
    communication = models.PositiveSmallIntegerField(choices=RATING_CHOICES)
    reliability = models.PositiveSmallIntegerField(choices=RATING_CHOICES)
    teamwork = models.PositiveSmallIntegerField(choices=RATING_CHOICES)

    strengths = models.TextField(max_length=1500, blank=True)
    areas_for_improvement = models.TextField(max_length=1500, blank=True)
    manager_comments = models.TextField(max_length=1500, blank=True)

    acknowledged_by_employee = models.BooleanField(default=False)
    acknowledged_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["cycle", "employee"], name="unique_review_per_cycle_per_employee")
        ]

    def __str__(self):
        return f"Review for {self.employee} — {self.cycle}"

    @property
    def average_rating(self):
        values = [self.quality_of_work, self.communication, self.reliability, self.teamwork]
        return round(sum(values) / len(values), 1)