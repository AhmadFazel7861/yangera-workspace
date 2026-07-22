from django.urls import path

from . import views

urlpatterns = [
    path("", views.notification_list, name="notification_list"),
    path("dropdown/", views.notification_dropdown, name="notification_dropdown"),
    path("<int:notification_id>/read/", views.notification_redirect, name="notification_redirect"),
    path("mark-all-read/", views.mark_all_read, name="mark_all_read"),
    path("clear-all/", views.clear_all_notifications, name="clear_all_notifications"),
    path("unread-count/", views.unread_count, name="notification_unread_count"),
]