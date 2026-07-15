from django.urls import path

from . import views

urlpatterns = [
    path("", views.project_list, name="project_list"),
    path("create/", views.project_create, name="project_create"),
    path("<int:project_id>/", views.project_detail, name="project_detail"),
    path("<int:project_id>/edit/", views.project_update, name="project_update"),
    path("<int:project_id>/delete/", views.project_delete, name="project_delete"),
    path("<int:project_id>/kanban/", views.project_kanban, name="project_kanban"),
    path("<int:project_id>/progress/", views.project_progress, name="project_progress"),
]