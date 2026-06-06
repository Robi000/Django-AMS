from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reports.permissions import IsCommitteeReporter, IsFinanceReporter
from apps.reports.services.dashboard_service import DashboardService


class ExecutiveDashboardAPIView(APIView):
    """Executive committee dashboard."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Dashboards"],
        summary="Executive governance dashboard",
        description=(
            "Return a compact executive summary for active committee users, "
            "including membership, approvals, finance, publications, jobs, "
            "certificates, and recent governance activity."
        ),
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        return Response(DashboardService.executive_dashboard())


class FinanceDashboardAPIView(APIView):
    """Finance committee dashboard."""

    permission_classes = [IsFinanceReporter]

    @extend_schema(
        tags=["Dashboards"],
        summary="Finance dashboard",
        description=(
            "Return account balances, monthly income/expense summaries, "
            "pending expense approvals, reconciliation state, and latest "
            "finance snapshots for authorized finance governance users."
        ),
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        return Response(DashboardService.finance_dashboard())


class MembershipDashboardAPIView(APIView):
    """Membership governance dashboard."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Dashboards"],
        summary="Membership dashboard",
        description=(
            "Return active member counts, expiring memberships, pending "
            "applications, and membership growth trends for committee users."
        ),
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        return Response(DashboardService.membership_dashboard())


class ApprovalDashboardAPIView(APIView):
    """Approval workload dashboard."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Dashboards"],
        summary="Approval workload dashboard",
        description=(
            "Return pending approvals, unresolved requests, participation "
            "metrics, and committee governance workload indicators."
        ),
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        return Response(DashboardService.approval_dashboard())
