from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """Allows Django templates to do dict[key] lookups with a variable key."""
    return dictionary.get(key)