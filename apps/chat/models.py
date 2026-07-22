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

    def pinned_message(self):
        return self.messages.filter(is_pinned=True, is_deleted=False).first()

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
    attachment = models.ForeignKey("files.FileUpload", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    is_read = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)
    forwarded_from = models.CharField(max_length=150, blank=True, help_text="Original sender name, if this message was forwarded.")
    is_pinned = models.BooleanField(default=False)
    reply_to = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="replies")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["conversation", "created_at"]),
        ]

    def __str__(self):
        return f"{self.sender}: {self.body[:30]}"

def group_avatar_upload_path(instance, filename):
    return f"group_avatars/{instance.id}/{filename}"


class GroupChat(models.Model):
    """A named, multi-participant chat room. Separate from Conversation
    (private 1-on-1 chat) since group chat has its own concerns:
    membership management, group admins, join/leave events."""

    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255, blank=True)
    avatar = models.ImageField(upload_to=group_avatar_upload_path, blank=True, null=True)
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

    def avatar_url(self):
        if self.avatar and hasattr(self.avatar, "url"):
            return self.avatar.url
        return None

    def last_message(self):
        return self.messages.order_by("-created_at").first()

    def pinned_message(self):
        return self.messages.filter(is_pinned=True, is_deleted=False).first()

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
    attachment = models.ForeignKey("files.FileUpload", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    is_deleted = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)
    forwarded_from = models.CharField(max_length=150, blank=True)
    is_pinned = models.BooleanField(default=False)
    reply_to = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="replies")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["group", "created_at"]),
        ]

    def __str__(self):
        return f"{self.sender} in {self.group}: {self.body[:30]}"        
    
class MessageReaction(models.Model):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    emoji = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["message", "user"], name="one_reaction_per_user_per_message")
        ]    


class GroupMessageReaction(models.Model):
    message = models.ForeignKey(GroupMessage, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    emoji = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["message", "user"], name="one_reaction_per_user_per_group_message")
        ]    

class TypingStatus(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="typing_statuses")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["conversation", "user"], name="one_typing_status_per_user_per_conv")
        ]        


class GroupTypingStatus(models.Model):
    group = models.ForeignKey(GroupChat, on_delete=models.CASCADE, related_name="typing_statuses")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["group", "user"], name="one_typing_status_per_user_per_group")
        ]        