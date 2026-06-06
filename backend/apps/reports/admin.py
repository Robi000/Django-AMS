from __future__ import annotations

from django.contrib import admin


class ReportsAdminSiteMixin:
    """Document the read-only nature of centralized reports in admin."""

    readonly_reporting_note = (
        "Reports are computed from source governance records and are not "
        "editable business data."
    )


admin.site.site_header = "Environmental AMS Administration"
