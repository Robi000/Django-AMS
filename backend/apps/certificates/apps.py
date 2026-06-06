from __future__ import annotations

from django.apps import AppConfig


class CertificatesConfig(AppConfig):
    """Certificate registry application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.certificates"
    verbose_name = "Certificates"

    def ready(self) -> None:
        """Load signal placeholders for certificate lifecycle events."""
        from . import signals  # noqa: F401
