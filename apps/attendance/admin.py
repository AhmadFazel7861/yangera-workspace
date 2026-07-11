from django.contrib import admin

from .models import AttendanceRecord


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("employee", "date", "clock_in", "clock_out", "hours_worked", "is_late")
    list_filter = ("is_late", "date")
    search_fields = ("employee__username",)