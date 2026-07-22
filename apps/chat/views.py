from django.contrib import messages

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.html import escape

from apps.accounts.models import CustomUser
from apps.notifications.models import Notification
from apps.notifications.utils import create_notification

from .forms import MessageForm
from .models import Conversation, Message
from django.db import models


@login_required
def inbox(request):
    conversations = Conversation.objects.filter(
        participant_one=request.user
    ) | Conversation.objects.filter(
        participant_two=request.user
    )
    conversations = conversations.select_related("participant_one", "participant_two").distinct()

    from .models import GroupChat
    groups = GroupChat.objects.filter(memberships__user=request.user).distinct().prefetch_related("memberships")

    return render(request, "chat/inbox.html", {"conversations": conversations, "groups": groups})


@login_required
def conversation_view(request, conversation_id):
    """The message thread for one conversation, plus the send-message form."""
    conversation = get_object_or_404(
        Conversation, id=conversation_id
    )

    if request.user not in [conversation.participant_one, conversation.participant_two]:
        return redirect("chat_inbox")

    other_user = conversation.other_participant(request.user)

    conversation.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    if request.method == "POST":
        form = MessageForm(request.POST, request.FILES)
        if form.is_valid():
            message = form.save(commit=False)
            message.conversation = conversation
            message.sender = request.user

            reply_to_id = form.cleaned_data.get("reply_to_id")
            if reply_to_id:
                message.reply_to = conversation.messages.filter(id=reply_to_id, is_deleted=False).first()

            uploaded = request.FILES.get("attachment_file")
            if uploaded:
                from apps.files.models import FileUpload
                file_obj = FileUpload.objects.create(
                    file=uploaded,
                    original_filename=uploaded.name,
                    uploaded_by=request.user,
                    file_size=uploaded.size,
                )
                message.attachment = file_obj

            message.save()
            conversation.save()

            create_notification(
                recipient=other_user,
                title=f"New message from {request.user.get_full_name() or request.user.username}",
                message=message.body[:80] if message.body else f"Sent a file: {message.attachment.original_filename}",
                category=Notification.Category.CHAT,
                link=f"/chat/{conversation.id}/",
                related_object=message,
            )
            return redirect("chat_conversation", conversation_id=conversation.id)
    else:
        form = MessageForm()

    messages_qs = conversation.messages.select_related("sender")

    # Sidebar needs the same conversation + group list as the inbox view,
    # so it's populated here too, not just on /chat/.
    all_conversations = Conversation.objects.filter(
        participant_one=request.user
    ) | Conversation.objects.filter(
        participant_two=request.user
    )
    all_conversations = all_conversations.select_related("participant_one", "participant_two").distinct()

    from .models import GroupChat
    all_groups = GroupChat.objects.filter(memberships__user=request.user).distinct().prefetch_related("memberships")

    return render(request, "chat/conversation.html", {
        "conversation": conversation,
        "other_user": other_user,
        "messages_list": messages_qs,
        "form": form,
        "conversations": all_conversations,
        "groups": all_groups,
    })

@login_required
def poll_new_messages(request, conversation_id):
    """
    AJAX endpoint: returns any messages newer than `after_id`, as a
    small HTML fragment. Called every few seconds by chat.js while a
    conversation is open, so new incoming messages appear without a
    full page reload.
    """
    conversation = get_object_or_404(Conversation, id=conversation_id)
    if request.user not in [conversation.participant_one, conversation.participant_two]:
        return JsonResponse({"error": "forbidden"}, status=403)

    after_id = int(request.GET.get("after_id", 0))
    new_messages = conversation.messages.filter(id__gt=after_id).select_related("sender")

    # Mark any newly-fetched incoming messages as read, since the user has the thread open.
    new_messages.exclude(sender=request.user).update(is_read=True)

    return render(request, "chat/_messages.html", {"messages_list": new_messages})


@login_required
def start_conversation(request, user_id):
    """
    Starts (or resumes) a conversation with another employee. Used by
    'Message' buttons elsewhere in the platform (e.g. Employee Directory,
    once we wire that link up).
    """
    other_user = get_object_or_404(CustomUser, id=user_id)
    if other_user == request.user:
        return redirect("chat_inbox")

    conversation = Conversation.get_or_create_between(request.user, other_user)
    return redirect("chat_conversation", conversation_id=conversation.id)
from django.http import JsonResponse
from django.utils import timezone


@login_required
def message_edit(request, message_id):
    message = get_object_or_404(Message, id=message_id, sender=request.user)
    if message.is_deleted:
        return JsonResponse({"error": "Cannot edit a deleted message."}, status=400)

    new_body = request.POST.get("body", "").strip()
    if not new_body:
        return JsonResponse({"error": "Message cannot be empty."}, status=400)

    message.body = new_body
    message.edited_at = timezone.now()
    message.save()
    return JsonResponse({"success": True, "body": message.body})


@login_required
def message_delete(request, message_id):
    message = get_object_or_404(Message, id=message_id, sender=request.user)
    message.is_deleted = True
    message.body = ""
    message.save()
    return JsonResponse({"success": True})


@login_required
def message_forward(request, message_id):
    original = get_object_or_404(Message, id=message_id)
    if original.is_deleted:
        return JsonResponse({"error": "Cannot forward a deleted message."}, status=400)

    if request.user not in [original.conversation.participant_one, original.conversation.participant_two]:
        return JsonResponse({"error": "Not allowed."}, status=403)

    target_type = request.POST.get("target_type")  # "conversation" or "group"
    target_id = request.POST.get("target_id")

    sender_name = original.sender.get_full_name() or original.sender.username

    if target_type == "conversation":
        target = get_object_or_404(Conversation, id=target_id)
        if request.user not in [target.participant_one, target.participant_two]:
            return JsonResponse({"error": "Not allowed."}, status=403)
        Message.objects.create(
            conversation=target, sender=request.user, body=original.body,
            attachment=original.attachment, forwarded_from=sender_name,
        )
        target.save()
    elif target_type == "group":
        from .models import GroupChat, GroupMessage
        target = get_object_or_404(GroupChat, id=target_id)
        if not target.is_member(request.user):
            return JsonResponse({"error": "Not allowed."}, status=403)
        GroupMessage.objects.create(
            group=target, sender=request.user, body=original.body,
            attachment=original.attachment, forwarded_from=sender_name,
        )
        target.save()
    else:
        return JsonResponse({"error": "Invalid target."}, status=400)

    return JsonResponse({"success": True})


@login_required
def forward_target_list(request):
    """Returns the list of conversations/groups the user can forward a message to."""
    conversations = Conversation.objects.filter(participant_one=request.user) | Conversation.objects.filter(participant_two=request.user)
    conversations = conversations.select_related("participant_one", "participant_two").distinct()

    from .models import GroupChat
    groups = GroupChat.objects.filter(memberships__user=request.user).distinct()

    return render(request, "chat/_forward_targets.html", {"conversations": conversations, "groups": groups})

@login_required
def check_read_status(request, conversation_id):
    """Returns which of the current user's sent messages have now been read,
    so the sender's tick marks can update without a full page reload."""
    conversation = get_object_or_404(Conversation, id=conversation_id)
    if request.user not in [conversation.participant_one, conversation.participant_two]:
        return JsonResponse({"error": "forbidden"}, status=403)

    read_message_ids = list(
        conversation.messages.filter(sender=request.user, is_read=True).values_list("id", flat=True)
    )
    return JsonResponse({"read_ids": read_message_ids})
@login_required
def sidebar_refresh(request):
    """Returns the refreshed conversation/group list fragment, polled
    periodically so new incoming messages show up without a page reload."""
    conversations = Conversation.objects.filter(participant_one=request.user) | Conversation.objects.filter(participant_two=request.user)
    conversations = conversations.select_related("participant_one", "participant_two").distinct()

    from .models import GroupChat
    groups = GroupChat.objects.filter(memberships__user=request.user).distinct().prefetch_related("memberships")

    return render(request, "chat/_conversation_list.html", {"conversations": conversations, "groups": groups})
from .models import MessageReaction

@login_required
def toggle_reaction(request, message_id):
    message = get_object_or_404(Message, id=message_id)
    emoji = request.POST.get("emoji")

    existing = MessageReaction.objects.filter(message=message, user=request.user).first()
    if existing and existing.emoji == emoji:
        existing.delete()  # tapping the same emoji again removes it
    elif existing:
        existing.emoji = emoji
        existing.save()
    else:
        MessageReaction.objects.create(message=message, user=request.user, emoji=emoji)

    reactions = list(message.reactions.values("emoji").annotate(count=models.Count("id")))
    return JsonResponse({"reactions": reactions})

@login_required
def clear_conversation(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id)
    if request.user not in [conversation.participant_one, conversation.participant_two]:
        return redirect("chat_inbox")
    conversation.messages.all().delete()
    messages.success(request, "Chat history cleared.")
    return redirect("chat_conversation", conversation_id=conversation.id)

from .models import TypingStatus


@login_required
def set_typing(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id)
    TypingStatus.objects.update_or_create(conversation=conversation, user=request.user)
    return JsonResponse({"ok": True})


@login_required
def check_typing(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id)
    other_user = conversation.other_participant(request.user)
    cutoff = timezone.now() - timezone.timedelta(seconds=4)
    is_typing = TypingStatus.objects.filter(conversation=conversation, user=other_user, updated_at__gte=cutoff).exists()
    return JsonResponse({"typing": is_typing})
@login_required
def toggle_pin_message(request, message_id):
    message = get_object_or_404(Message, id=message_id)
    conversation = message.conversation
    if request.user not in [conversation.participant_one, conversation.participant_two]:
        return JsonResponse({"error": "forbidden"}, status=403)

    if message.is_pinned:
        message.is_pinned = False
        message.save(update_fields=["is_pinned"])
    else:
        conversation.messages.filter(is_pinned=True).update(is_pinned=False)
        message.is_pinned = True
        message.save(update_fields=["is_pinned"])

    return JsonResponse({"success": True})


@login_required
def pinned_banner(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id)
    if request.user not in [conversation.participant_one, conversation.participant_two]:
        return JsonResponse({"error": "forbidden"}, status=403)

    pinned = conversation.pinned_message()
    return render(request, "chat/_pinned_banner.html", {"pinned": pinned, "scope": "private"})


@login_required
def sidebar_typing_status(request):
    """Returns which of the user's conversations/groups currently have
    someone typing, so the sidebar preview text can show 'typing...'."""
    from .models import TypingStatus, GroupTypingStatus, GroupChat

    cutoff = timezone.now() - timezone.timedelta(seconds=4)

    conversations = Conversation.objects.filter(participant_one=request.user) | Conversation.objects.filter(participant_two=request.user)
    conv_typing = {}
    for conv in conversations.distinct():
        other = conv.other_participant(request.user)
        conv_typing[conv.id] = TypingStatus.objects.filter(
            conversation=conv, user=other, updated_at__gte=cutoff
        ).exists()

    groups = GroupChat.objects.filter(memberships__user=request.user).distinct()
    group_typing = {}
    for group in groups:
        typers = GroupTypingStatus.objects.filter(
            group=group, updated_at__gte=cutoff
        ).exclude(user=request.user).select_related("user")
        group_typing[group.id] = [t.user.get_full_name() or t.user.username for t in typers]

    return JsonResponse({"conversations": conv_typing, "groups": group_typing})