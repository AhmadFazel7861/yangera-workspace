from django.contrib import admin

from .models import Note


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "color", "is_pinned", "updated_at")
    filter_horizontal = ("shared_with",)