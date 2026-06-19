from __future__ import annotations

from datetime import date, timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.core.choices import MembershipStatus
from apps.members.models import Member, RenewalStatus

from ..selectors.membership_selectors import MembershipSelectors


class MembershipReportingService:
    """Centralized membership reporting calculations."""

    @staticmethod
    def get_member_totals(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        queryset = MembershipSelectors.members(
            start_date=start_date,
            end_date=end_date,
        )
        return {
            "total_members": queryset.count(),
            "active_members": queryset.filter(
                status=MembershipStatus.ACTIVE,
            ).count(),
            "expired_members": queryset.filter(
                status=MembershipStatus.EXPIRED,
            ).count(),
            "suspended_members": queryset.filter(
                status=MembershipStatus.SUSPENDED,
            ).count(),
            "free_members": queryset.filter(
                membership_type__requires_payment=False,
            ).count(),
        }

    @staticmethod
    def get_membership_type_breakdown(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        queryset = MembershipSelectors.members(
            start_date=start_date,
            end_date=end_date,
        )
        return list(
            queryset.values("membership_type__display_order", "membership_type__name")
            .annotate(total=Count("id"))
            .order_by("membership_type__display_order", "membership_type__name")
        )

    @staticmethod
    def get_membership_status_breakdown(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        queryset = MembershipSelectors.members(
            start_date=start_date,
            end_date=end_date,
        )
        return list(
            queryset.values("status")
            .annotate(total=Count("id"))
            .order_by("status")
        )

    @staticmethod
    def get_expiring_memberships(days: int = 30) -> list[dict]:
        today = timezone.localdate()
        cutoff = today + timedelta(days=days)
        queryset = (
            Member.objects.select_related("user", "membership_type")
            .filter(
                status=MembershipStatus.ACTIVE,
                expiry_date__gte=today,
                expiry_date__lte=cutoff,
            )
            .order_by("expiry_date")
        )
        return [
            {
                "member_number": member.member_number,
                "email": member.user.email,
                "membership_type": member.membership_type.name,
                "expiry_date": member.expiry_date,
            }
            for member in queryset
        ]

    @staticmethod
    def get_expired_memberships() -> int:
        today = timezone.localdate()
        return Member.objects.filter(
            Q(status=MembershipStatus.EXPIRED) | Q(expiry_date__lt=today)
        ).count()

    @staticmethod
    def get_renewal_statistics(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        queryset = MembershipSelectors.renewals(
            start_date=start_date,
            end_date=end_date,
        )
        by_status = list(
            queryset.values("renewal_status")
            .annotate(total=Count("id"))
            .order_by("renewal_status")
        )
        return {
            "total_renewals": queryset.count(),
            "completed": queryset.filter(
                renewal_status=RenewalStatus.COMPLETED,
            ).count(),
            "pending": queryset.filter(
                renewal_status=RenewalStatus.PENDING,
            ).count(),
            "by_status": by_status,
        }

    @staticmethod
    def get_application_statistics(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        queryset = MembershipSelectors.applications(
            start_date=start_date,
            end_date=end_date,
        )
        approved = queryset.filter(status=MembershipStatus.APPROVED).count()
        rejected = queryset.filter(status=MembershipStatus.REJECTED).count()
        total = queryset.count()
        monthly = list(
            queryset.annotate(month=TruncMonth("submitted_at"))
            .values("month")
            .annotate(total=Count("id"))
            .order_by("month")
        )
        return {
            "total_applications": total,
            "approved": approved,
            "rejected": rejected,
            "pending": queryset.filter(
                status__in=[
                    MembershipStatus.APPLIED,
                    MembershipStatus.UNDER_REVIEW,
                ]
            ).count(),
            "approval_rate": _rate(approved, total),
            "rejection_rate": _rate(rejected, total),
            "monthly_trends": monthly,
        }

    @staticmethod
    def get_summary(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        return {
            "totals": MembershipReportingService.get_member_totals(
                start_date=start_date,
                end_date=end_date,
            ),
            "by_type": (
                MembershipReportingService.get_membership_type_breakdown(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "by_status": (
                MembershipReportingService.get_membership_status_breakdown(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "renewals": MembershipReportingService.get_renewal_statistics(
                start_date=start_date,
                end_date=end_date,
            ),
            "applications": (
                MembershipReportingService.get_application_statistics(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
        }


def _rate(count: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round((count / total) * 100, 2)
