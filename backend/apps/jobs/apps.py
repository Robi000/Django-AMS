from django.apps import AppConfig


class JobsConfig(AppConfig):
    """Application configuration for the governed job board."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.jobs"
    label = "jobs"
    verbose_name = "Jobs"

    def ready(self) -> None:
        """Register job-domain signal handlers."""
        import apps.jobs.signals  # noqa: F401
