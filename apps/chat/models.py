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

    body = models.TextField(max_length=4000, blank=True)

    attachment = models.ForeignKey(
        "files.FileUpload",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["conversation", "created_at"]),
        ]

    def __str__(self):
        return f"{self.sender}: {self.body[:30]}"

class GroupChat(models.Model):
    """A named, multi-participant chat room. Separate from Conversation
    (private 1-on-1 chat) since group chat has its own concerns:
    membership management, group admins, join/leave events."""

    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_groups",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.name

    def last_message(self):
        return self.messages.order_by("-created_at").first()

    def member_count(self):
        return self.memberships.count()

    def is_member(self, user):
        return self.memberships.filter(user=user).exists()

    def is_admin_of_group(self, user):
        return self.memberships.filter(user=user, is_group_admin=True).exists()

    def unread_count_for(self, user):
        try:
            membership = self.memberships.get(user=user)
        except GroupChatMembership.DoesNotExist:
            return 0
        return self.messages.filter(created_at__gt=membership.last_read_at).exclude(sender=user).count()


class GroupChatMembership(models.Model):
    """Join table: which users belong to which group, and who administers it."""

    group = models.ForeignKey(GroupChat, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="group_memberships")
    is_group_admin = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)
    last_read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["group", "user"], name="unique_group_membership")
        ]

    def __str__(self):
        return f"{self.user} in {self.group}"


class GroupMessage(models.Model):
    group = models.ForeignKey(GroupChat, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_group_messages")

    body = models.TextField(max_length=4000, blank=True)

    attachment = models.ForeignKey(
        "files.FileUpload",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["group", "created_at"]),
        ]

    def __str__(self):
        return f"{self.sender} in {self.group}: {self.body[:30]}"        