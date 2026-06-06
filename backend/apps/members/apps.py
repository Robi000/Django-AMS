from django.apps import AppConfig


class MembersConfig(AppConfig):
    """Application configuration for membership domain models."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.members"
    label = "members"
    verbose_name = "Membership"
