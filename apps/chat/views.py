from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.html import escape

from apps.accounts.models import CustomUser
from apps.notifications.models import Notification
from apps.notifications.utils import create_notification

from .forms import MessageForm
from .models import Conversation, Message


@login_required
def inbox(request):
    """List of the logged-in user's private conversations AND groups, merged and sorted by recent activity."""
    conversations = Conversation.objects.filter(
        participant_one=request.user
    ) | Conversation.objects.filter(
        participant_two=request.user
    )
    conversations = conversations.select_related("participant_one", "participant_two").distinct()

    from .models import GroupChat
    groups = GroupChat.objects.filter(memberships__user=request.user).distinct()

    return render(request, "chat/inbox.html", {"conversations": conversations, "groups": groups})


@login_required
def conversation_view(request, conversation_id):
    """The message thread for one conversation, plus the send-message form."""
    conversation = get_object_or_404(
        Conversation, id=conversation_id
    )

    # Security check: only the two actual participants may view this conversation.
    if request.user not in [conversation.participant_one, conversation.participant_two]:
        return redirect("chat_inbox")

    other_user = conversation.other_participant(request.user)

    # Mark incoming messages as read now that the user is viewing this thread.
    conversation.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    if request.method == "POST":
        form = MessageForm(request.POST, request.FILES)
        if form.is_valid():
            message = form.save(commit=False)
            message.conversation = conversation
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

    return render(request, "chat/conversation.html", {
        "conversation": conversation,
        "other_user": other_user,
        "messages_list": messages_qs,
        "form": form,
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