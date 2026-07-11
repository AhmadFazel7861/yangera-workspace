from django.urls import path

from . import views

urlpatterns = [
    path("", views.folder_view, name="file_manager_root"),
    path("folder/<int:folder_id>/", views.folder_view, name="file_manager_folder"),
    path("folder/create/", views.folder_create, name="folder_create"),
    path("folder/<int:folder_id>/create-subfolder/", views.folder_create, name="folder_create_sub"),
    path("upload/", views.file_upload, name="file_upload_root"),
    path("folder/<int:folder_id>/upload/", views.file_upload, name="file_upload"),
    path("<int:file_id>/download/", views.file_download, name="file_download"),
    path("<int:file_id>/delete/", views.file_delete, name="file_delete"),
]