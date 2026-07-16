from django.urls import path

from . import views

urlpatterns = [
    path("", views.backup_list, name="backup_list"),
    path("trigger/", views.trigger_backup, name="trigger_backup"),
    path("download/<str:filename>/", views.download_backup, name="download_backup"),
]