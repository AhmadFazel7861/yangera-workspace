import os

from django.conf import settings
from django.core.exceptions import ValidationError


def validate_file_extension(value):
    ext = os.path.splitext(value.name)[1].lower()
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise ValidationError(
            f"File type '{ext}' is not allowed. Allowed types: {', '.join(settings.ALLOWED_UPLOAD_EXTENSIONS)}"
        )


def validate_file_size(value):
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if value.size > max_bytes:
        raise ValidationError(f"File too large. Maximum allowed size is {settings.MAX_UPLOAD_SIZE_MB}MB.")