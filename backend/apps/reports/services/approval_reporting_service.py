from __future__ import annotations

from datetime import date

from django.db.models import Count

from apps.approvals.models import ApprovalOutcome
from apps.core.choices import ApprovalStatus

from ..selectors.approval_selectors import ApprovalSelectors


class ApprovalReportingService:
    """Approval engine analytics across all governance domains."""

    @staticmethod
    def get_pending_approvals() -> list[dict]:
        return [
            {
                "id": str(request.id),
                "action_type": request.action_type,
                "requested_by": (
                    request.requested_by.email if request.requested_by else ""
                ),
                "created_at": request.created_at,
                "vote_count": request.votes.count(),
            }
            for request in ApprovalSelectors.pending_requests()
        ]

    @staticmethod
    def get_status_breakdown(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        queryset = ApprovalSelectors.approval_requests(
            start_date=start_date,
            end_date=end_date,
        )
        return list(
            queryset.values("status")
            .annotate(total=Count("id"))
            .order_by("status")
        )

    @staticmethod
    def get_success_failure_rates(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        outcomes = ApprovalOutcome.objects.select_related("approval_request")
        if start_date:
            outcomes = outcomes.filter(resolved_at__date__gte=start_date)
        if end_date:
            outcomes = outcomes.filter(resolved_at__date__lte=end_date)
        total = outcomes.count()
        approved = outcomes.filter(
            final_status=ApprovalStatus.APPROVED,
        ).count()
        rejected = outcomes.filter(
            final_status=ApprovalStatus.REJECTED,
        ).count()
        return {
            "resolved": total,
            "approved": approved,
            "rejected": rejected,
            "approval_rate": _rate(approved, total),
            "rejection_rate": _rate(rejected, total),
        }

    @staticmethod
    def get_turnaround_time() -> dict:
        durations = []
        outcomes = ApprovalOutcome.objects.select_related(
            "approval_request",
        ).exclude(approval_request__created_at__isnull=True)
        for outcome in outcomes:
            durations.append(
                outcome.resolved_at - outcome.approval_request.created_at
            )
        if not durations:
            return {"average_seconds": 0, "resolved_count": 0}
        average = sum(
            duration.total_seconds() for duration in durations
        ) / len(durations)
        return {
            "average_seconds": round(average, 2),
            "resolved_count": len(durations),
        }

    @staticmethod
    def get_committee_participation(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        votes = ApprovalSelectors.votes(
            start_date=start_date,
            end_date=end_date,
        )
        return list(
            votes.values(
                "voter__email",
                "committee_position",
            )
            .annotate(total_votes=Count("id"))
            .order_by("-total_votes", "voter__email")
        )

    @staticmethod
    def get_voting_statistics(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        votes = ApprovalSelectors.votes(
            start_date=start_date,
            end_date=end_date,
        )
        return list(
            votes.values("decision")
            .annotate(total=Count("id"))
            .order_by("decision")
        )

    @staticmethod
    def get_bottlenecks() -> list[dict]:
        return list(
            ApprovalSelectors.pending_requests()
            .values("action_type")
            .annotate(total=Count("id"))
            .order_by("-total", "action_type")
        )

    @staticmethod
    def get_summary(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        return {
            "pending_count": ApprovalSelectors.pending_requests().count(),
            "pending": ApprovalReportingService.get_pending_approvals(),
            "status_breakdown": (
                ApprovalReportingService.get_status_breakdown(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "success_failure": (
                ApprovalReportingService.get_success_failure_rates(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "turnaround": ApprovalReportingService.get_turnaround_time(),
            "participation": (
                ApprovalReportingService.get_committee_participation(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "voting_statistics": (
                ApprovalReportingService.get_voting_statistics(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "bottlenecks": ApprovalReportingService.get_bottlenecks(),
        }


def _rate(count: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round((count / total) * 100, 2)
