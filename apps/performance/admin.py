from django.contrib import admin

from .models import PerformanceReview, ReviewCycle


@admin.register(ReviewCycle)
class ReviewCycleAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "is_active")


@admin.register(PerformanceReview)
class PerformanceReviewAdmin(admin.ModelAdmin):
    list_display = ("employee", "cycle", "reviewer", "average_rating", "acknowledged_by_employee")