from django.conf import settings
from django.db import models


class Note(models.Model):
    """
    A quick, informal note. Plain text (not Markdown, unlike the Wiki)
    — this is meant for speed, not formatting. Private by default;
    sharing is opt-in per note via `shared_with`.
    """

    class Color(models.TextChoices):
        DEFAULT = "DEFAULT", "Default"
        YELLOW = "YELLOW", "Yellow"
        BLUE = "BLUE", "Blue"
        GREEN = "GREEN", "Green"
        PINK = "PINK", "Pink"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_notes")
    title = models.CharField(max_length=100, blank=True)
    content = models.TextField(max_length=3000, blank=True)
    color = models.CharField(max_length=10, choices=Color.choices, default=Color.DEFAULT)
    is_pinned = models.BooleanField(default=False)
    shared_with = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="shared_notes")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_pinned", "-updated_at"]
        indexes = [
            models.Index(fields=["owner", "is_pinned"]),
        ]

    def __str__(self):
        return self.title or f"Note by {self.owner} ({self.created_at.date()})"

    def can_view(self, user):
        return self.owner_id == user.id or self.shared_with.filter(id=user.id).exists()

    def can_edit(self, user):
        # Same rule as can_view for now — shared notes are read/write,
        # matching the simple "shared" mental model described above.
        return self.can_view(user)