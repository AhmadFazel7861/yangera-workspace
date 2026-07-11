from django.contrib import admin

from .models import Conversation, GroupChat, GroupChatMembership, GroupMessage, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ("sender", "body", "created_at", "is_read")


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("participant_one", "participant_two", "updated_at")
    inlines = [MessageInline]


class GroupMembershipInline(admin.TabularInline):
    model = GroupChatMembership
    extra = 0


@admin.register(GroupChat)
class GroupChatAdmin(admin.ModelAdmin):
    list_display = ("name", "created_by", "member_count", "updated_at")
    inlines = [GroupMembershipInline]