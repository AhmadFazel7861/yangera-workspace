import uuid

from django.conf import settings
from django.db import models


class Meeting(models.Model):
    """
    A scheduled or instant video meeting. `room_id` is a random UUID
    used as the WebRTC signaling "room" — anyone with this ID (and
    who is a participant) can join the same call.
    """

    title = models.CharField(max_length=150)
    room_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="hosted_meetings")
    participants = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="meetings", blank=True)
    project = models.ForeignKey("projects.Project", on_delete=models.SET_NULL, null=True, blank=True, related_name="meetings")
    scheduled_for = models.DateTimeField(null=True, blank=True, help_text="Leave blank for an instant meeting.")
    created_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def is_participant(self, user):
        return self.host_id == user.id or self.participants.filter(id=user.id).exists()

    @property
    def is_instant(self):
        return self.scheduled_for is None