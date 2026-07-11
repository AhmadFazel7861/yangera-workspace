from django.urls import path

from . import views

urlpatterns = [
    path("my/", views.my_leave, name="my_leave"),
    path("request/", views.request_leave, name="request_leave"),
    path("approvals/", views.approval_queue, name="approval_queue"),
    path("<int:request_id>/review/", views.review_leave_request, name="review_leave_request"),
    path("<int:request_id>/cancel/", views.cancel_leave_request, name="cancel_leave_request"),
]