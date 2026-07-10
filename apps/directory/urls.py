from django.urls import path

from . import views

urlpatterns = [
    path("", views.employee_list, name="employee_list"),
    path("add/", views.employee_create, name="employee_create"),
    path("<int:user_id>/", views.employee_detail, name="employee_detail"),
    path("<int:user_id>/edit/", views.employee_update, name="employee_update"),
    path("<int:user_id>/toggle-active/", views.employee_toggle_active, name="employee_toggle_active"),
]