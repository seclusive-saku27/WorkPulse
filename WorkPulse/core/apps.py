from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        from django.contrib.auth.models import User
        from django.db.models.signals import post_save

        def create_profile(sender, instance, created, **kwargs):
            if created:
                from .models import Profile
                Profile.objects.get_or_create(user=instance)

        post_save.connect(create_profile, sender=User)
