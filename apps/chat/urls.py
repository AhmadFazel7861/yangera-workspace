from django.urls import path

from . import views

urlpatterns = [
    path("", views.inbox, name="chat_inbox"),
    path("start/<int:user_id>/", views.start_conversation, name="chat_start"),
    path("<int:conversation_id>/", views.conversation_view, name="chat_conversation"),
    path("<int:conversation_id>/poll/", views.poll_new_messages, name="chat_poll"),
]