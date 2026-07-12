from django.contrib import admin

from .models import DailyReport


@admin.register(DailyReport)
class DailyReportAdmin(admin.ModelAdmin):
    list_display = ("employee", "date", "created_at")
    list_filter = ("date",)
    search_fields = ("employee__username", "summary")