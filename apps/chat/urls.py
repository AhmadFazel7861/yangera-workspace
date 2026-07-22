from django.urls import path

from . import group_views, views

urlpatterns = [
    path("", views.inbox, name="chat_inbox"),
    path("start/<int:user_id>/", views.start_conversation, name="chat_start"),
    path("forward-targets/", views.forward_target_list, name="forward_target_list"),
    path("message/<int:message_id>/edit/", views.message_edit, name="message_edit"),
    path("message/<int:message_id>/delete/", views.message_delete, name="message_delete"),
    path("message/<int:message_id>/forward/", views.message_forward, name="message_forward"),
    path("<int:conversation_id>/", views.conversation_view, name="chat_conversation"),
    path("<int:conversation_id>/poll/", views.poll_new_messages, name="chat_poll"),
    path("<int:conversation_id>/read-status/", views.check_read_status, name="chat_read_status"),
    path("<int:conversation_id>/clear/", views.clear_conversation, name="clear_conversation"),
    path("<int:conversation_id>/typing/set/", views.set_typing, name="set_typing"),
    path("<int:conversation_id>/typing/check/", views.check_typing, name="check_typing"),

    path("group/create/", group_views.group_create, name="group_create"),
    path("group/message/<int:message_id>/edit/", group_views.group_message_edit, name="group_message_edit"),
    path("group/message/<int:message_id>/delete/", group_views.group_message_delete, name="group_message_delete"),
    path("group/message/<int:message_id>/react/", group_views.group_toggle_reaction, name="group_toggle_reaction"),
    path("group/<int:group_id>/", group_views.group_conversation_view, name="group_chat_conversation"),
    path("group/<int:group_id>/poll/", group_views.group_poll_new_messages, name="group_chat_poll"),
    path("group/<int:group_id>/members/", group_views.group_members_view, name="group_members"),
    path("group/<int:group_id>/edit/", group_views.group_edit, name="group_edit"),
    path("group/<int:group_id>/delete/", group_views.group_delete, name="group_delete"),
    path("group/<int:group_id>/typing/set/", group_views.group_set_typing, name="group_set_typing"),
    path("group/<int:group_id>/typing/check/", group_views.group_check_typing, name="group_check_typing"),
    path("sidebar-refresh/", views.sidebar_refresh, name="chat_sidebar_refresh"),
    path("typing-summary/", views.sidebar_typing_status, name="chat_typing_summary"),
    path("message/<int:message_id>/react/", views.toggle_reaction, name="toggle_reaction"),
    path("message/<int:message_id>/pin/", views.toggle_pin_message, name="toggle_pin_message"),
    path("<int:conversation_id>/pinned/", views.pinned_banner, name="pinned_banner"),
    path("group/message/<int:message_id>/pin/", group_views.group_toggle_pin_message, name="group_toggle_pin_message"),
    path("group/<int:group_id>/pinned/", group_views.group_pinned_banner, name="group_pinned_banner"),
]