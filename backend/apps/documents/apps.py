from __future__ import annotations

from django.apps import AppConfig


class DocumentsConfig(AppConfig):
    """Governance-grade document management application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.documents"
    verbose_name = "Documents"

    def ready(self) -> None:
        """Load lightweight document lifecycle signals."""
        from . import signals  # noqa: F401
