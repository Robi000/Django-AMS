from __future__ import annotations

import django_filters

from .models import Document


class DocumentFilter(django_filters.FilterSet):
    """Filter documents by governance metadata and dates."""

    created_after = django_filters.DateTimeFilter(
        field_name="created_at",
        lookup_expr="gte",
    )
    created_before = django_filters.DateTimeFilter(
        field_name="created_at",
        lookup_expr="lte",
    )

    class Meta:
        model = Document
        fields = {
            "status": ["exact"],
            "category": ["exact"],
            "owner": ["exact"],
            "requires_approval": ["exact"],
            "department_tags": ["exact"],
        }
