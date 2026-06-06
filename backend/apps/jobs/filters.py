from __future__ import annotations

import django_filters

from .models import JobPost


class JobPostFilter(django_filters.FilterSet):
    """Filter job posts by taxonomy, status, location, and date window."""

    country = django_filters.CharFilter(
        field_name="location__country",
        lookup_expr="iexact",
    )
    city = django_filters.CharFilter(
        field_name="location__city",
        lookup_expr="iexact",
    )
    remote_allowed = django_filters.BooleanFilter(
        field_name="location__remote_allowed"
    )
    deadline_after = django_filters.DateTimeFilter(
        field_name="deadline",
        lookup_expr="gte",
    )
    deadline_before = django_filters.DateTimeFilter(
        field_name="deadline",
        lookup_expr="lte",
    )
    published_only = django_filters.BooleanFilter(
        method="filter_published_only"
    )

    class Meta:
        model = JobPost
        fields = {
            "category": ["exact"],
            "status": ["exact"],
        }

    def filter_published_only(self, queryset, name, value):
        """Restrict to published jobs when requested."""
        if value:
            return queryset.filter(status="published")
        return queryset
