import os

from django.core.exceptions import ValidationError

ALLOWED_AVATAR_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp"]
MAX_AVATAR_SIZE_MB = 3


def validate_avatar_extension(value):
    """
    Only allow specific image extensions for avatars. Checked in
    addition to (not instead of) Django's ImageField content validation.
    """
    ext = os.path.splitext(value.name)[1].lower()
    if ext not in ALLOWED_AVATAR_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file type '{ext}'. Allowed types: {', '.join(ALLOWED_AVATAR_EXTENSIONS)}"
        )


def validate_avatar_size(value):
    """Reject avatar uploads larger than MAX_AVATAR_SIZE_MB."""
    max_bytes = MAX_AVATAR_SIZE_MB * 1024 * 1024
    if value.size > max_bytes:
        raise ValidationError(
            f"File too large. Maximum allowed size is {MAX_AVATAR_SIZE_MB}MB."
        )