from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from .forms import FileUploadForm, FolderCreateForm
from .models import FileUpload, Folder


@login_required
def folder_view(request, folder_id=None):
    """
    Shows the contents of a folder (or the root, if folder_id is None):
    its subfolders and files, filtered to what the current user is
    allowed to see.
    """
    folder = get_object_or_404(Folder, id=folder_id) if folder_id else None

    if folder and not folder.can_view(request.user):
        messages.error(request, "You don't have permission to view this folder.")
        return redirect("file_manager_root")

    if folder:
        subfolders = folder.subfolders.all()
        files = folder.files.all()
    else:
        subfolders = Folder.objects.filter(parent__isnull=True)
        files = FileUpload.objects.filter(folder__isnull=True, uploaded_by=request.user)

    visible_subfolders = [f for f in subfolders if f.can_view(request.user)]
    visible_files = [f for f in files if f.can_view(request.user)]

    folder_form = FolderCreateForm()
    upload_form = FileUploadForm()

    return render(request, "files/folder_view.html", {
        "current_folder": folder,
        "breadcrumbs": folder.get_breadcrumbs() if folder else [],
        "subfolders": visible_subfolders,
        "files": visible_files,
        "folder_form": folder_form,
        "upload_form": upload_form,
    })


@login_required
def folder_create(request, folder_id=None):
    parent = get_object_or_404(Folder, id=folder_id) if folder_id else None

    if request.method == "POST":
        form = FolderCreateForm(request.POST)
        if form.is_valid():
            new_folder = form.save(commit=False)
            new_folder.parent = parent
            new_folder.created_by = request.user
            new_folder.save()
            messages.success(request, f"Folder '{new_folder.name}' created.")

    if parent:
        return redirect("file_manager_folder", folder_id=parent.id)
    return redirect("file_manager_root")


@login_required
def file_upload(request, folder_id=None):
    folder = get_object_or_404(Folder, id=folder_id) if folder_id else None

    if request.method == "POST":
        form = FileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.save(commit=False)
            uploaded_file.folder = folder
            uploaded_file.uploaded_by = request.user
            uploaded_file.original_filename = request.FILES["file"].name
            uploaded_file.file_size = request.FILES["file"].size
            uploaded_file.save()
            messages.success(request, f"'{uploaded_file.original_filename}' uploaded successfully.")
        else:
            messages.error(request, " ".join(form.errors.get("file", ["Upload failed."])))

    if folder:
        return redirect("file_manager_folder", folder_id=folder.id)
    return redirect("file_manager_root")


@login_required
def file_download(request, file_id):
    """
    Secure download endpoint — checks permission BEFORE serving the
    file, rather than relying on the media URL being hard to guess.
    """
    file_obj = get_object_or_404(FileUpload, id=file_id)

    if not file_obj.can_view(request.user):
        raise Http404("File not found.")

    try:
        return FileResponse(
            file_obj.file.open("rb"),
            as_attachment=True,
            filename=file_obj.original_filename,
        )
    except FileNotFoundError:
        raise Http404("File not found on disk.")


@login_required
def file_delete(request, file_id):
    file_obj = get_object_or_404(FileUpload, id=file_id)

    can_delete = file_obj.uploaded_by_id == request.user.id or request.user.is_admin or request.user.is_super_admin
    if not can_delete:
        messages.error(request, "You don't have permission to delete this file.")
    else:
        folder_id = file_obj.folder_id
        file_obj.file.delete(save=False)  # removes the actual file from disk
        file_obj.delete()
        messages.success(request, "File deleted.")
        if folder_id:
            return redirect("file_manager_folder", folder_id=folder_id)
        return redirect("file_manager_root")

    return redirect("file_manager_root")