from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.models import CustomUser
from apps.notifications.models import Notification
from apps.notifications.utils import create_notification

from .group_forms import GroupChatCreateForm, GroupMessageForm
from .models import GroupChat, GroupChatMembership, GroupMessage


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

    return render(request, "chat/group_conversation.html", {
        "group": group,
        "messages_list": messages_qs,
        "form": form,
        "membership": membership,
        "is_group_admin": membership.is_group_admin or request.user.is_super_admin,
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

            from apps.accounts.models import CustomUser
            from apps.notifications.models import Notification
            from apps.notifications.utils import create_notification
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