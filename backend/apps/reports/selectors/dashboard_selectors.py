from __future__ import annotations

from apps.approvals.models import ApprovalAuditTrail


class DashboardSelectors:
    """Small shared selectors used by dashboard services."""

    @staticmethod
    def recent_governance_actions(limit: int = 10):
        return ApprovalAuditTrail.objects.select_related(
            "approval_request",
            "actor",
        ).order_by("-timestamp")[:limit]
