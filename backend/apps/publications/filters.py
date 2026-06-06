from __future__ import annotations

import django_filters

from .models import Publication


class PublicationFilter(django_filters.FilterSet):
    """Filter publications by governance, taxonomy, author, and dates."""

    published_only = django_filters.BooleanFilter(
        method="filter_published_only"
    )
    published_after = django_filters.DateTimeFilter(
        field_name="published_at",
        lookup_expr="gte",
    )
    published_before = django_filters.DateTimeFilter(
        field_name="published_at",
        lookup_expr="lte",
    )
    created_after = django_filters.DateTimeFilter(
        field_name="created_at",
        lookup_expr="gte",
    )
    created_before = django_filters.DateTimeFilter(
        field_name="created_at",
        lookup_expr="lte",
    )

    class Meta:
        model = Publication
        fields = {
            "category": ["exact"],
            "status": ["exact"],
            "author_user": ["exact"],
            "tags": ["exact"],
            "visibility": ["exact"],
        }

    def filter_published_only(self, queryset, name, value):
        """Restrict to published publications when requested."""
        if value:
            return queryset.filter(status="published")
        return queryset
