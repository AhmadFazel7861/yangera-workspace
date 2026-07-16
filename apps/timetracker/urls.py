from django.urls import path

from . import views

urlpatterns = [
    path("start/<int:task_id>/", views.start_timer, name="start_timer"),
    path("stop/<int:task_id>/", views.stop_timer, name="stop_timer"),
    path("status/", views.current_timer_status, name="current_timer_status"),
    path("my-log/", views.my_time_log, name="my_time_log"),
]