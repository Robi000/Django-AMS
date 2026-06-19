from __future__ import annotations

import django_filters

from apps.members.models import (
    Member,
    MembershipApplication,
    MembershipRenewal,
    MembershipType,
)


class MembershipTypeFilter(django_filters.FilterSet):
    """Filter membership types by catalogue status and payment rules."""

    active = django_filters.BooleanFilter(field_name="is_active")
    payment_required = django_filters.BooleanFilter(
        field_name="requires_payment"
    )
    free = django_filters.BooleanFilter(
        field_name="requires_payment",
        exclude=True,
    )

    class Meta:
        model = MembershipType
        fields = {
            "is_active": ["exact"],
            "requires_payment": ["exact"],
        }


class MemberFilter(django_filters.FilterSet):
    """Filter members by lifecycle state, type, and expiry window."""

    expiry_date_after = django_filters.DateFilter(
        field_name="expiry_date", lookup_expr="gte"
    )
    expiry_date_before = django_filters.DateFilter(
        field_name="expiry_date", lookup_expr="lte"
    )

    class Meta:
        model = Member
        fields = {
            "status": ["exact"],
            "membership_type": ["exact"],
        }


class MembershipApplicationFilter(django_filters.FilterSet):
    """Filter applications by status, membership type, and submit window."""

    submitted_at_after = django_filters.DateTimeFilter(
        field_name="submitted_at", lookup_expr="gte"
    )
    submitted_at_before = django_filters.DateTimeFilter(
        field_name="submitted_at", lookup_expr="lte"
    )

    class Meta:
        model = MembershipApplication
        fields = {
            "status": ["exact"],
            "membership_type": ["exact"],
        }


class MembershipRenewalFilter(django_filters.FilterSet):
    """Filter renewal records by payment and renewal workflow state."""

    class Meta:
        model = MembershipRenewal
        fields = {
            "payment_status": ["exact"],
            "renewal_status": ["exact"],
        }
