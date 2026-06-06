from __future__ import annotations

from django.db.models import Count
from django.db.models.functions import TruncMonth

from apps.jobs.models import JobPost, JobStatus
from apps.members.models import Member
from apps.publications.models import Publication, PublicationStatus

from ..selectors.dashboard_selectors import DashboardSelectors
from .analytics_service import AnalyticsService
from .approval_reporting_service import ApprovalReportingService
from .certificate_reporting_service import CertificateReportingService
from .finance_reporting_service import FinanceReportingService
from .membership_reporting_service import MembershipReportingService


class DashboardService:
    """Centralized governance dashboard payload builder."""

    @staticmethod
    def executive_dashboard() -> dict:
        return AnalyticsService.cached_metric(
            namespace="dashboard:executive",
            params={},
            calculator=DashboardService._build_executive_dashboard,
        )

    @staticmethod
    def finance_dashboard() -> dict:
        return AnalyticsService.cached_metric(
            namespace="dashboard:finance",
            params={},
            calculator=DashboardService._build_finance_dashboard,
        )

    @staticmethod
    def membership_dashboard() -> dict:
        return AnalyticsService.cached_metric(
            namespace="dashboard:membership",
            params={},
            calculator=DashboardService._build_membership_dashboard,
        )

    @staticmethod
    def approval_dashboard() -> dict:
        return AnalyticsService.cached_metric(
            namespace="dashboard:approvals",
            params={},
            calculator=DashboardService._build_approval_dashboard,
        )

    @staticmethod
    def _build_executive_dashboard() -> dict:
        membership = MembershipReportingService.get_member_totals()
        finance = FinanceReportingService.get_finance_totals()
        approvals = ApprovalReportingService.get_summary()
        certificates = CertificateReportingService.get_certificate_totals()
        return {
            "members": membership,
            "pending_approvals": approvals["pending_count"],
            "finance": finance,
            "active_publications": Publication.objects.filter(
                status=PublicationStatus.PUBLISHED,
            ).count(),
            "active_jobs": JobPost.objects.filter(
                status=JobStatus.PUBLISHED,
            ).count(),
            "certificates": certificates,
            "recent_governance_actions": _recent_actions(),
        }

    @staticmethod
    def _build_finance_dashboard() -> dict:
        return {
            "balances": FinanceReportingService.get_bank_account_summaries(),
            "totals": FinanceReportingService.get_finance_totals(),
            "monthly_movement": (
                FinanceReportingService.get_monthly_balance_movement()
            ),
            "pending_expense_approvals": (
                ApprovalReportingService.get_bottlenecks()
            ),
            "reconciliation": (
                FinanceReportingService.get_reconciliation_summaries()
            ),
        }

    @staticmethod
    def _build_membership_dashboard() -> dict:
        return {
            "totals": MembershipReportingService.get_member_totals(),
            "expiring_memberships": (
                MembershipReportingService.get_expiring_memberships()
            ),
            "applications": (
                MembershipReportingService.get_application_statistics()
            ),
            "growth": _member_growth(),
        }

    @staticmethod
    def _build_approval_dashboard() -> dict:
        approval_summary = ApprovalReportingService.get_summary()
        return {
            "pending": approval_summary["pending"],
            "pending_count": approval_summary["pending_count"],
            "participation": approval_summary["participation"],
            "workload": approval_summary["bottlenecks"],
            "turnaround": approval_summary["turnaround"],
        }


def _recent_actions() -> list[dict]:
    return [
        {
            "action": item.action,
            "actor": item.actor.email if item.actor else "",
            "approval_request": str(item.approval_request_id),
            "timestamp": item.timestamp,
        }
        for item in DashboardSelectors.recent_governance_actions()
    ]


def _member_growth() -> list[dict]:
    return list(
        Member.objects.annotate(month=TruncMonth("join_date"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
    )
