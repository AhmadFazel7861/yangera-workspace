from django.urls import path

from . import views

urlpatterns = [
    path("", views.meeting_list, name="meeting_list"),
    path("create/", views.meeting_create, name="meeting_create"),
    path("instant/", views.instant_meeting, name="instant_meeting"),
    path("<uuid:room_id>/", views.meeting_room, name="meeting_room"),
    path("<uuid:room_id>/invite/", views.meeting_invite, name="meeting_invite"),
    path("<uuid:room_id>/delete/", views.meeting_delete, name="meeting_delete"),
]