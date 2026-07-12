from django.contrib import admin

from .models import CompanyEvent


@admin.register(CompanyEvent)
class CompanyEventAdmin(admin.ModelAdmin):
    list_display = ("title", "date", "created_by")