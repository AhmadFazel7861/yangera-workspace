from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.models import CustomUser
from apps.notifications.models import Notification
from apps.notifications.utils import create_notification

from .group_forms import GroupChatCreateForm, GroupChatEditForm, GroupMessageForm
from .models import Conversation, GroupChat, GroupChatMembership, GroupMessage


@login_required
def group_create(request):
    if request.method == "POST":
        form = GroupChatCreateForm(request.POST)
        if form.is_valid():
            group = form.save(commit=False)
            group.created_by = request.user
            group.save()

            selected_members = list(form.cleaned_data["members"])
            if request.user not in selected_members:
                selected_members.append(request.user)

            for member in selected_members:
                GroupChatMembership.objects.create(
                    group=group,
                    user=member,
                    is_group_admin=(member == request.user),
                )

            messages.success(request, f"Group '{group.name}' created successfully.")
            return redirect("group_chat_conversation", group_id=group.id)
    else:
        form = GroupChatCreateForm()

    return render(request, "chat/group_create.html", {"form": form})


@login_required
def group_conversation_view(request, group_id):
    group = get_object_or_404(GroupChat, id=group_id)

    if not group.is_member(request.user):
        messages.error(request, "You are not a member of this group.")
        return redirect("chat_inbox")

    membership = GroupChatMembership.objects.get(group=group, user=request.user)

    if request.method == "POST":
        form = GroupMessageForm(request.POST, request.FILES)
        if form.is_valid():
            message = form.save(commit=False)
            message.group = group
            message.sender = request.user

            reply_to_id = form.cleaned_data.get("reply_to_id")
            if reply_to_id:
                message.reply_to = group.messages.filter(id=reply_to_id, is_deleted=False).first()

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

            group.save()

            other_members = group.memberships.exclude(user=request.user).select_related("user")
            for member_ship in other_members:
                create_notification(
                    recipient=member_ship.user,
                    title=f"New message in {group.name}",
                    message=(message.body[:60] if message.body else f"Sent a file: {message.attachment.original_filename}"),
                    category=Notification.Category.CHAT,
                    link=f"/chat/group/{group.id}/",
                    related_object=message,
                )

            return redirect("group_chat_conversation", group_id=group.id)
    else:
        form = GroupMessageForm()

    # Mark as read now that they're viewing it.
    membership.last_read_at = timezone.now()
    membership.save(update_fields=["last_read_at"])

    messages_qs = group.messages.select_related("sender")

    all_conversations = Conversation.objects.filter(
        participant_one=request.user
    ) | Conversation.objects.filter(
        participant_two=request.user
    )
    all_conversations = all_conversations.select_related("participant_one", "participant_two").distinct()

    all_groups = GroupChat.objects.filter(memberships__user=request.user).distinct().prefetch_related("memberships")

    return render(request, "chat/group_conversation.html", {
        "group": group,
        "messages_list": messages_qs,
        "form": form,
        "membership": membership,
        "is_group_admin": membership.is_group_admin or request.user.is_super_admin,
        "conversations": all_conversations,
        "groups": all_groups,
    })


@login_required
def group_poll_new_messages(request, group_id):
    group = get_object_or_404(GroupChat, id=group_id)
    if not group.is_member(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)

    after_id = int(request.GET.get("after_id", 0))
    new_messages = group.messages.filter(id__gt=after_id).select_related("sender")

    if new_messages.exists():
        membership = GroupChatMembership.objects.get(group=group, user=request.user)
        membership.last_read_at = timezone.now()
        membership.save(update_fields=["last_read_at"])

    return render(request, "chat/_group_messages.html", {"messages_list": new_messages})


@login_required
def group_members_view(request, group_id):
    group = get_object_or_404(GroupChat, id=group_id)
    if not group.is_member(request.user):
        return redirect("chat_inbox")

    is_group_admin = group.is_admin_of_group(request.user) or request.user.is_super_admin
    memberships = group.memberships.select_related("user").all()

    available_to_add = CustomUser.objects.filter(is_active_employee=True).exclude(
        id__in=memberships.values_list("user_id", flat=True)
    )

    if request.method == "POST" and is_group_admin:
        action = request.POST.get("action")
        target_user_id = request.POST.get("user_id")

        if action == "add" and target_user_id:
            target_user = get_object_or_404(CustomUser, id=target_user_id)
            GroupChatMembership.objects.get_or_create(group=group, user=target_user)
            messages.success(request, f"{target_user.get_full_name() or target_user.username} added to the group.")

        elif action == "remove" and target_user_id:
            removed_user_id = int(target_user_id)
            GroupChatMembership.objects.filter(group=group, user_id=removed_user_id).delete()

            try:
                removed_user = CustomUser.objects.get(id=removed_user_id)
                create_notification(
                    recipient=removed_user,
                    title="Removed from group",
                    message=f"You were removed from '{group.name}'",
                    category=Notification.Category.CHAT,
                )
            except CustomUser.DoesNotExist:
                pass

            messages.success(request, "Member removed from the group.")

        return redirect("group_members", group_id=group.id)

    return render(request, "chat/group_members.html", {
        "group": group,
        "memberships": memberships,
        "available_to_add": available_to_add,
        "is_group_admin": is_group_admin,
    })


@login_required
def group_edit(request, group_id):
    group = get_object_or_404(GroupChat, id=group_id)
    is_group_admin = group.is_admin_of_group(request.user) or request.user.is_super_admin

    if not is_group_admin:
        return redirect("group_members", group_id=group.id)

    if request.method == "POST":
        form = GroupChatEditForm(request.POST, request.FILES, instance=group)
        if form.is_valid():
            form.save()
            messages.success(request, "Group updated successfully.")
            return redirect("group_members", group_id=group.id)
    else:
        form = GroupChatEditForm(instance=group)

    return render(request, "chat/group_edit.html", {"group": group, "form": form})


@login_required
def group_delete(request, group_id):
    group = get_object_or_404(GroupChat, id=group_id)

    if not request.user.is_super_admin:
        return redirect("chat_inbox")

    if request.method == "POST":
        group_name = group.name
        group.delete()
        messages.success(request, f"Group '{group_name}' has been deleted.")
        return redirect("chat_inbox")

    return redirect("group_members", group_id=group.id)


@login_required
def group_message_edit(request, message_id):
    message = get_object_or_404(GroupMessage, id=message_id, sender=request.user)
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
def group_message_delete(request, message_id):
    message = get_object_or_404(GroupMessage, id=message_id)

    is_owner = message.sender_id == request.user.id
    is_privileged = request.user.is_super_admin or message.group.is_admin_of_group(request.user)

    if not is_owner and not is_privileged:
        return JsonResponse({"error": "Not allowed."}, status=403)

    message.is_deleted = True
    message.body = ""
    message.save()
    return JsonResponse({"success": True})


@login_required
def group_toggle_reaction(request, message_id):
    from django.db import models as db_models
    from .models import GroupMessageReaction

    message = get_object_or_404(GroupMessage, id=message_id)
    if not message.group.is_member(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)

    emoji = request.POST.get("emoji")

    existing = GroupMessageReaction.objects.filter(message=message, user=request.user).first()
    if existing and existing.emoji == emoji:
        existing.delete()
    elif existing:
        existing.emoji = emoji
        existing.save()
    else:
        GroupMessageReaction.objects.create(message=message, user=request.user, emoji=emoji)

    reactions = list(message.reactions.values("emoji").annotate(count=db_models.Count("id")))
    return JsonResponse({"reactions": reactions})


@login_required
def group_set_typing(request, group_id):
    from .models import GroupTypingStatus

    group = get_object_or_404(GroupChat, id=group_id)
    if not group.is_member(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)

    GroupTypingStatus.objects.update_or_create(group=group, user=request.user)
    return JsonResponse({"ok": True})


@login_required
def group_check_typing(request, group_id):
    from .models import GroupTypingStatus

    group = get_object_or_404(GroupChat, id=group_id)
    if not group.is_member(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)

    cutoff = timezone.now() - timezone.timedelta(seconds=4)
    typing_statuses = GroupTypingStatus.objects.filter(
        group=group, updated_at__gte=cutoff
    ).exclude(user=request.user).select_related("user", "user__profile")

    typers = [
        {
            "name": t.user.get_full_name() or t.user.username,
            "avatar_url": t.user.profile.avatar_url(),
        }
        for t in typing_statuses
    ]
    return JsonResponse({"typers": typers})
@login_required
def group_toggle_pin_message(request, message_id):
    message = get_object_or_404(GroupMessage, id=message_id)
    group = message.group

    if not group.is_member(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)

    is_privileged = request.user.is_super_admin or group.is_admin_of_group(request.user)
    if not is_privileged:
        return JsonResponse({"error": "Only group admins can pin messages."}, status=403)

    if message.is_pinned:
        message.is_pinned = False
        message.save(update_fields=["is_pinned"])
    else:
        group.messages.filter(is_pinned=True).update(is_pinned=False)
        message.is_pinned = True
        message.save(update_fields=["is_pinned"])

    return JsonResponse({"success": True})


@login_required
def group_pinned_banner(request, group_id):
    group = get_object_or_404(GroupChat, id=group_id)
    if not group.is_member(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)

    pinned = group.pinned_message()
    return render(request, "chat/_pinned_banner.html", {"pinned": pinned, "scope": "group"})