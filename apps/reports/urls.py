from django.urls import path

from . import views

urlpatterns = [
    path("submit/", views.submit_report, name="submit_report"),
    path("my/", views.my_reports, name="my_reports"),
    path("team-digest/", views.team_digest, name="team_digest"),
]