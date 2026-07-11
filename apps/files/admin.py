from django.contrib import admin

from .models import FileUpload, Folder


@admin.register(Folder)
class FolderAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "created_by", "is_company_wide", "created_at")


@admin.register(FileUpload)
class FileUploadAdmin(admin.ModelAdmin):
    list_display = ("original_filename", "folder", "uploaded_by", "file_size_display", "uploaded_at")