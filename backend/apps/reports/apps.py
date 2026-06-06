from __future__ import annotations

from django.apps import AppConfig


class ReportsConfig(AppConfig):
    """Read-only reporting and dashboard layer."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.reports"
    verbose_name = "Reports"
