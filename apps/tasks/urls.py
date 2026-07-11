from django.urls import path

from . import views

urlpatterns = [
    path("", views.task_list, name="task_list"),
    path("create/", views.task_create, name="task_create"),
    path("workload/", views.my_workload, name="my_workload"),
    path("workload/team/", views.team_workload, name="team_workload"),
    path("<int:task_id>/", views.task_detail, name="task_detail"),
    path("<int:task_id>/edit/", views.task_update, name="task_update"),
    path("<int:task_id>/quick-status/", views.task_quick_status_update, name="task_quick_status"),
    path("<int:task_id>/update-status-ajax/", views.task_update_status_ajax, name="task_update_status_ajax"),
    path("<int:task_id>/delete/", views.task_delete, name="task_delete"),
]