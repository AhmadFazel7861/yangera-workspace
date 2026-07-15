from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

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

    return render(request, "meetings/meeting_room.html", {"meeting": meeting})


@login_required
def instant_meeting(request):
    """Quick 'Start a Meeting Now' — creates a meeting with just the creator, others join via link/invite added later."""
    meeting = Meeting.objects.create(title=f"Instant Meeting — {request.user.get_full_name() or request.user.username}", host=request.user)
    meeting.participants.add(request.user)
    return redirect("meeting_room", room_id=meeting.room_id)