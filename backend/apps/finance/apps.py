from __future__ import annotations

from django.apps import AppConfig


class FinanceConfig(AppConfig):
    """Governance-grade finance application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.finance"
    verbose_name = "Finance"

    def ready(self) -> None:
        """Load finance approval outcome handlers and signal placeholders."""
        from . import signals  # noqa: F401
