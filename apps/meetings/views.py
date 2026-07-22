from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import CustomUser
from apps.notifications.models import Notification
from apps.notifications.utils import create_notification

from .forms import MeetingCreateForm
from .models import Meeting


@login_required
def meeting_list(request):
    meetings = (Meeting.objects.filter(host=request.user) | Meeting.objects.filter(participants=request.user)).distinct()
    return render(request, "meetings/meeting_list.html", {"meetings": meetings})


@login_required
def meeting_create(request):
    if request.method == "POST":
        form = MeetingCreateForm(request.POST)
        if form.is_valid():
            meeting = form.save(commit=False)
            meeting.host = request.user
            meeting.save()
            form.save_m2m()

            for participant in meeting.participants.all():
                if participant != request.user:
                    create_notification(
                        recipient=participant,
                        title="You've been invited to a meeting",
                        message=meeting.title,
                        category=Notification.Category.GENERAL,
                        link=f"/meetings/{meeting.room_id}/",
                        related_object=meeting,
                    )

            messages.success(request, f"Meeting '{meeting.title}' created.")
            return redirect("meeting_room", room_id=meeting.room_id)
    else:
        form = MeetingCreateForm()

    return render(request, "meetings/meeting_form.html", {"form": form})


@login_required
def meeting_room(request, room_id):
    meeting = get_object_or_404(Meeting, room_id=room_id)

    if not meeting.is_participant(request.user):
        messages.error(request, "You're not a participant in this meeting.")
        return redirect("meeting_list")

    already_in_meeting_ids = list(meeting.participants.values_list("id", flat=True))
    if meeting.host_id:
        already_in_meeting_ids.append(meeting.host_id)

    available_to_invite = CustomUser.objects.filter(is_active_employee=True).exclude(id__in=already_in_meeting_ids)

    return render(request, "meetings/meeting_room.html", {
        "meeting": meeting,
        "available_to_invite": available_to_invite,
    })


@login_required
def meeting_invite(request, room_id):
    """Add one or more existing users to an in-progress or upcoming meeting,
    notifying them the same way meeting_create does for initial invitees."""
    meeting = get_object_or_404(Meeting, room_id=room_id)

    if not meeting.is_participant(request.user):
        messages.error(request, "You're not a participant in this meeting.")
        return redirect("meeting_list")

    if request.method == "POST":
        invitee_ids = request.POST.getlist("invitees")
        users_to_invite = CustomUser.objects.filter(id__in=invitee_ids, is_active_employee=True)

        invited_count = 0
        for user in users_to_invite:
            if not meeting.participants.filter(id=user.id).exists() and user.id != meeting.host_id:
                meeting.participants.add(user)
                create_notification(
                    recipient=user,
                    title="You've been invited to a meeting",
                    message=meeting.title,
                    category=Notification.Category.GENERAL,
                    link=f"/meetings/{meeting.room_id}/",
                    related_object=meeting,
                )
                invited_count += 1

        if invited_count:
            messages.success(request, f"Invited {invited_count} {'person' if invited_count == 1 else 'people'} to the meeting.")
        else:
            messages.info(request, "No new people were invited.")

    return redirect("meeting_room", room_id=meeting.room_id)


@login_required
def instant_meeting(request):
    """Quick 'Start a Meeting Now' — creates a meeting with just the creator, others join via link/invite added later."""
    meeting = Meeting.objects.create(title=f"Instant Meeting — {request.user.get_full_name() or request.user.username}", host=request.user)
    meeting.participants.add(request.user)
    return redirect("meeting_room", room_id=meeting.room_id)

@login_required
def meeting_delete(request, room_id):
    meeting = get_object_or_404(Meeting, room_id=room_id)

    if meeting.host_id != request.user.id and not (request.user.is_admin or request.user.is_super_admin):
        messages.error(request, "Only the host or an Admin can delete this meeting.")
        return redirect("meeting_list")

    meeting_title = meeting.title
    meeting.delete()
    messages.success(request, f"Meeting '{meeting_title}' deleted.")
    return redirect("meeting_list")