from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import NoteForm, ShareNoteForm
from .models import Note


@login_required
def notes_list(request):
    owned = Note.objects.filter(owner=request.user)
    shared = Note.objects.filter(shared_with=request.user)
    notes = (owned | shared).distinct()

    form = NoteForm()
    share_form = ShareNoteForm()

    return render(request, "notes/notes_list.html", {"notes": notes, "form": form, "share_form": share_form})


@login_required
def note_create(request):
    if request.method == "POST":
        form = NoteForm(request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.owner = request.user
            note.save()
            messages.success(request, "Note created.")
    return redirect("notes_list")


@login_required
def note_update(request, note_id):
    note = get_object_or_404(Note, id=note_id)
    if not note.can_edit(request.user):
        messages.error(request, "You don't have permission to edit this note.")
        return redirect("notes_list")

    if request.method == "POST":
        form = NoteForm(request.POST, instance=note)
        if form.is_valid():
            form.save()
    return redirect("notes_list")


@login_required
def note_delete(request, note_id):
    note = get_object_or_404(Note, id=note_id)
    if note.owner_id != request.user.id:
        messages.error(request, "Only the note's owner can delete it.")
    else:
        note.delete()
        messages.success(request, "Note deleted.")
    return redirect("notes_list")


@login_required
def note_toggle_pin(request, note_id):
    note = get_object_or_404(Note, id=note_id)
    if note.can_edit(request.user):
        note.is_pinned = not note.is_pinned
        note.save(update_fields=["is_pinned"])
    return redirect("notes_list")


@login_required
def note_share(request, note_id):
    note = get_object_or_404(Note, id=note_id, owner=request.user)  # only the owner can manage sharing

    if request.method == "POST":
        form = ShareNoteForm(request.POST)
        if form.is_valid():
            note.shared_with.add(form.cleaned_data["user"])
            messages.success(request, f"Note shared with {form.cleaned_data['user'].get_full_name() or form.cleaned_data['user'].username}.")

    return redirect("notes_list")


@login_required
def note_unshare(request, note_id, user_id):
    note = get_object_or_404(Note, id=note_id, owner=request.user)
    note.shared_with.remove(user_id)
    messages.success(request, "Removed from note sharing.")
    return redirect("notes_list")