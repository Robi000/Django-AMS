from django.apps import AppConfig


class PublicationsConfig(AppConfig):
    """Application configuration for governed association publications."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.publications"
    label = "publications"
    verbose_name = "Publications"

    def ready(self) -> None:
        """Register publication governance signal handlers."""
        import apps.publications.signals  # noqa: F401
