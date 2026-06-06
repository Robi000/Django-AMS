from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Application configuration for identity and governance models."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    label = "accounts"
    verbose_name = "Accounts and Governance"

    def ready(self) -> None:
        """Register account integrations when Django starts."""
        import apps.accounts.api.schema  # noqa: F401
        import apps.accounts.signals  # noqa: F401
