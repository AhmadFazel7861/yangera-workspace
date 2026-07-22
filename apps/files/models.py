import os
import uuid

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models

from .validators import validate_file_extension, validate_file_size


class Folder(models.Model):
    """Self-referencing folder structure, so folders can be nested
    arbitrarily deep (like a real file system)."""

    name = models.CharField(max_length=150)
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="subfolders"
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    is_company_wide = models.BooleanField(
        default=True,
        help_text="If checked, all employees can view this folder. If unchecked, only the creator and Admins can.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_breadcrumbs(self):
        """Returns a list of ancestor folders, root-first, for breadcrumb navigation."""
        breadcrumbs = []
        current = self
        while current is not None:
            breadcrumbs.insert(0, current)
            current = current.parent
        return breadcrumbs

    def can_view(self, user):
        if user.is_admin or user.is_super_admin:
            return True
        if self.is_company_wide:
            return True
        return self.created_by_id == user.id


def upload_to_secure_path(instance, filename):
    """
    Stores the file under a random UUID-based path, NOT the original
    filename. Prevents directory traversal attacks and filename
    collisions between different users' uploads.
    """
    ext = os.path.splitext(filename)[1]
    random_name = f"{uuid.uuid4().hex}{ext}"
    return f"uploads/{random_name}"


class FileUpload(models.Model):
    """
    A single uploaded file. Can optionally live inside a Folder (File
    Manager use case) OR be attached to any other object via the
    generic relation below (e.g. a chat Message) — or both are left
    null if attached directly without a folder, like a chat attachment.
    """

    file = models.FileField(
        upload_to=upload_to_secure_path,
        validators=[validate_file_extension, validate_file_size],
    )
    original_filename = models.CharField(max_length=255)
    folder = models.ForeignKey(Folder, on_delete=models.CASCADE, null=True, blank=True, related_name="files")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    file_size = models.PositiveIntegerField(help_text="Size in bytes")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    # Generic relation — lets ANY future feature (chat, tasks, projects)
    # attach files without files needing to know about them in advance.
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_object = GenericForeignKey("content_type", "object_id")

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.original_filename

    def file_size_display(self):
        size = self.file_size
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    def file_extension(self):
        return os.path.splitext(self.original_filename)[1].lower().lstrip(".")

    IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}
    VIDEO_EXTENSIONS = {"mp4", "mov", "webm", "avi"}

    def is_image(self):
        return self.file_extension() in self.IMAGE_EXTENSIONS

    def is_video(self):
        return self.file_extension() in self.VIDEO_EXTENSIONS

    def can_view(self, user):
        if user.is_admin or user.is_super_admin:
            return True
        if self.folder:
            return self.folder.can_view(user)
        return self.uploaded_by_id == user.id