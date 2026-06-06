from __future__ import annotations

import django_filters

from .models import Certificate


class CertificateFilter(django_filters.FilterSet):
    """Filter certificates by owner, lifecycle status, and date ranges."""

    issued_after = django_filters.DateTimeFilter(
        field_name="issued_date",
        lookup_expr="gte",
    )
    issued_before = django_filters.DateTimeFilter(
        field_name="issued_date",
        lookup_expr="lte",
    )
    expiry_after = django_filters.DateTimeFilter(
        field_name="expiry_date",
        lookup_expr="gte",
    )
    expiry_before = django_filters.DateTimeFilter(
        field_name="expiry_date",
        lookup_expr="lte",
    )

    class Meta:
        model = Certificate
        fields = {
            "status": ["exact"],
            "user": ["exact"],
        }
