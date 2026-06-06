from __future__ import annotations

from datetime import date

from apps.approvals.models import ApprovalRequest, ApprovalVote
from apps.core.choices import ApprovalStatus


class ApprovalSelectors:
    """Read-optimized approval query builders."""

    @staticmethod
    def approval_requests(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        queryset = ApprovalRequest.objects.select_related(
            "rule",
            "requested_by",
            "content_type",
        ).prefetch_related("votes")
        if start_date:
            queryset = queryset.filter(created_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__date__lte=end_date)
        return queryset

    @staticmethod
    def pending_requests():
        return ApprovalSelectors.approval_requests().filter(
            status=ApprovalStatus.PENDING,
        )

    @staticmethod
    def votes(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ):
        queryset = ApprovalVote.objects.select_related(
            "approval_request",
            "voter",
        )
        if start_date:
            queryset = queryset.filter(timestamp__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(timestamp__date__lte=end_date)
        return queryset
