from django import template

register = template.Library()


@register.filter
def other_participant(conversation, current_user):
    """Template filter version of Conversation.other_participant(), since
    Django templates cannot call methods that require arguments directly."""
    return conversation.other_participant(current_user)

@register.filter
def unread_count_for(conversation, user):
    return conversation.unread_count_for(user)