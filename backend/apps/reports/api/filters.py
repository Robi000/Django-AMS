from __future__ import annotations

import django_filters


class ReportDateRangeFilterMixin:
    """Reusable date-range filter fields for future report filtersets."""

    start_date = django_filters.DateFilter(
        field_name="created_at",
        lookup_expr="date__gte",
    )
    end_date = django_filters.DateFilter(
        field_name="created_at",
        lookup_expr="date__lte",
    )
