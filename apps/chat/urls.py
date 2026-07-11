from django.urls import path

from . import group_views, views

urlpatterns = [
    path("", views.inbox, name="chat_inbox"),
    path("start/<int:user_id>/", views.start_conversation, name="chat_start"),
    path("<int:conversation_id>/", views.conversation_view, name="chat_conversation"),
    path("<int:conversation_id>/poll/", views.poll_new_messages, name="chat_poll"),

    path("group/create/", group_views.group_create, name="group_create"),
    path("group/<int:group_id>/", group_views.group_conversation_view, name="group_chat_conversation"),
    path("group/<int:group_id>/poll/", group_views.group_poll_new_messages, name="group_chat_poll"),
    path("group/<int:group_id>/members/", group_views.group_members_view, name="group_members"),
]