from django.contrib import admin

from .models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("actor", "action", "description", "created_at")
    list_filter = ("action",)
    search_fields = ("description", "actor__username")