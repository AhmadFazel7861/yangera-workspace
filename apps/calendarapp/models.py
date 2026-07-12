from django.conf import settings
from django.db import models


class CompanyEvent(models.Model):
    """
    Company-wide calendar events — holidays, all-hands meetings, etc.
    Everything ELSE on the calendar (task due dates, approved leave,
    project timelines) is read live from those apps' own models, not
    duplicated here.
    """

    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    date = models.DateField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date"]

    def __str__(self):
        return f"{self.title} ({self.date})"