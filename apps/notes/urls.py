from django.urls import path

from . import views

urlpatterns = [
    path("", views.notes_list, name="notes_list"),
    path("create/", views.note_create, name="note_create"),
    path("<int:note_id>/edit/", views.note_update, name="note_update"),
    path("<int:note_id>/delete/", views.note_delete, name="note_delete"),
    path("<int:note_id>/pin/", views.note_toggle_pin, name="note_toggle_pin"),
    path("<int:note_id>/share/", views.note_share, name="note_share"),
    path("<int:note_id>/unshare/<int:user_id>/", views.note_unshare, name="note_unshare"),
]