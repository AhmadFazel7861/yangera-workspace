from django.urls import path

from . import views

urlpatterns = [
    path("", views.calendar_view, name="calendar_view"),
    path("event/create/", views.company_event_create, name="company_event_create"),
    path("event/<int:event_id>/delete/", views.company_event_delete, name="company_event_delete"),
]