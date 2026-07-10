from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import CustomUser, UserProfile


@receiver(post_save, sender=CustomUser)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Automatically create a UserProfile whenever a new CustomUser is
    created (including via createsuperuser), so we never have to
    remember to do this manually.
    """
    if created:
        UserProfile.objects.create(user=instance)