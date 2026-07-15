from django.urls import path

from . import views

urlpatterns = [
    path("toggle-theme/", views.toggle_theme, name="toggle_theme"),
    path("settings/", views.company_settings_view, name="company_settings"),
]