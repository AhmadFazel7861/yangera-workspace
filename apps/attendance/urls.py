from django.urls import path

from . import views

urlpatterns = [
    path("clock-in/", views.clock_in, name="clock_in"),
    path("clock-out/", views.clock_out, name="clock_out"),
    path("clock-status/", views.clock_status_json, name="clock_status_json"),
    path("my/", views.my_attendance, name="my_attendance"),
    path("team/", views.team_attendance_today, name="team_attendance_today"),
]