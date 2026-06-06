from __future__ import annotations

from datetime import date

from apps.members.models import (
    Member,
    MembershipApplication,
    MembershipRenewal,
)


class MembershipSelectors:
    """Read-optimized membership query builders."""

    @staticmethod
    def members(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        queryset = Member.objects.select_related("user", "membership_type")
        if start_date:
            queryset = queryset.filter(join_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(join_date__lte=end_date)
        return queryset

    @staticmethod
    def applications(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        queryset = MembershipApplication.objects.select_related(
            "applicant",
            "membership_type",
        )
        if start_date:
            queryset = queryset.filter(submitted_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(submitted_at__date__lte=end_date)
        return queryset

    @staticmethod
    def renewals(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        queryset = MembershipRenewal.objects.select_related(
            "member",
            "member__membership_type",
        )
        if start_date:
            queryset = queryset.filter(created_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__date__lte=end_date)
        return queryset
