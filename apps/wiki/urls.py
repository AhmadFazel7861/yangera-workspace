from django.urls import path

from . import views

urlpatterns = [
    path("", views.article_list, name="article_list"),
    path("create/", views.article_create, name="article_create"),
    path("category/create/", views.category_create, name="category_create"),
    path("<slug:slug>/", views.article_detail, name="article_detail"),
    path("<slug:slug>/edit/", views.article_update, name="article_update"),
    path("<slug:slug>/history/", views.article_history, name="article_history"),
    path("<slug:slug>/restore/<int:revision_id>/", views.article_restore_revision, name="article_restore_revision"),
]