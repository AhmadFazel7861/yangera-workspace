from django.urls import path

from . import views

urlpatterns = [
    path("cycles/", views.cycle_list, name="cycle_list"),
    path("cycles/create/", views.cycle_create, name="cycle_create"),
    path("cycles/<int:cycle_id>/review/create/", views.review_create, name="review_create"),
    path("reviews/my/", views.my_reviews, name="my_reviews"),
    path("reviews/<int:review_id>/", views.review_detail, name="review_detail"),
    path("reviews/<int:review_id>/edit/", views.review_update, name="review_update"),
    path("reviews/<int:review_id>/delete/", views.review_delete, name="review_delete"),
]