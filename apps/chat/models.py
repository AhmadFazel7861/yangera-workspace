from django.conf import settings
from django.db import models


class Conversation(models.Model):
    """
    A private, one-on-one conversation between exactly two users.
    Group chat (Phase 12) uses a separate model — kept apart deliberately
    so private chat logic never has to account for 3+ participants.
    """

    participant_one = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations_as_participant_one",
    )
    participant_two = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations_as_participant_two",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)  # bumped whenever a new message is sent

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["participant_one", "participant_two"],
                name="unique_conversation_pair",
            )
        ]

    def __str__(self):
        return f"Conversation: {self.participant_one} & {self.participant_two}"

    def other_participant(self, current_user):
        """Given one participant, returns the other one."""
        return self.participant_two if self.participant_one_id == current_user.id else self.participant_one

    def last_message(self):
        return self.messages.order_by("-created_at").first()

    def unread_count_for(self, user):
        return self.messages.filter(is_read=False).exclude(sender=user).count()

    @classmethod
    def get_or_create_between(cls, user_a, user_b):
        """
        Always stores the pair in a consistent order (lower id first)
        so the same two users never accidentally get two separate
        conversation rows depending on who started it.
        """
        first, second = sorted([user_a, user_b], key=lambda u: u.id)
        conversation, _ = cls.objects.get_or_create(participant_one=first, participant_two=second)
        return conversation


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages")
    body = models.TextField(max_length=4000)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["conversation", "created_at"]),
        ]

    def __str__(self):
        return f"{self.sender}: {self.body[:30]}"