from django.apps import AppConfig


class ApprovalsConfig(AppConfig):
    """Application configuration for the generic governance engine."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.approvals"
    label = "approvals"
    verbose_name = "Approvals and Governance"
