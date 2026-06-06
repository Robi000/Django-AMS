from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reports.permissions import IsCommitteeReporter, IsFinanceReporter
from apps.reports.services import (
    ApprovalReportingService,
    CertificateReportingService,
    FinanceReportingService,
    MembershipReportingService,
    PublicationReportingService,
)

from .serializers import (
    DateRangeQuerySerializer,
    ExpiringMembershipQuerySerializer,
    FinanceReportQuerySerializer,
    month_bounds,
)


class MembershipSummaryAPIView(APIView):
    """Committee-only membership reporting summary."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Membership reporting summary",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = DateRangeQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return Response(
            MembershipReportingService.get_summary(**serializer.validated_data)
        )


class ExpiringMembershipsAPIView(APIView):
    """Committee-only expiring membership report."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Expiring memberships report",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = ExpiringMembershipQuerySerializer(
            data=request.query_params,
        )
        serializer.is_valid(raise_exception=True)
        return Response(
            {
                "results": (
                    MembershipReportingService.get_expiring_memberships(
                        days=serializer.validated_data["days"],
                    )
                )
            }
        )


class RenewalAnalyticsAPIView(APIView):
    """Committee-only renewal analytics."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Membership renewal analytics",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = DateRangeQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return Response(
            MembershipReportingService.get_renewal_statistics(
                **serializer.validated_data
            )
        )


class FinanceMonthlySummaryAPIView(APIView):
    """Finance-only monthly official summary."""

    permission_classes = [IsFinanceReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Monthly finance report",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = FinanceReportQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        start_date, end_date = month_bounds(
            serializer.validated_data.get("year"),
            serializer.validated_data.get("month"),
        )
        start_date = serializer.validated_data.get("start_date") or start_date
        end_date = serializer.validated_data.get("end_date") or end_date
        return Response(
            FinanceReportingService.get_summary(
                start_date=start_date,
                end_date=end_date,
            )
        )


class FinanceBalanceMovementAPIView(APIView):
    """Finance-only balance movement analytics."""

    permission_classes = [IsFinanceReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Finance balance movement report",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = FinanceReportQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return Response(
            {
                "results": (
                    FinanceReportingService.get_monthly_balance_movement(
                        year=serializer.validated_data.get("year"),
                    )
                )
            }
        )


class FinanceReconciliationSummaryAPIView(APIView):
    """Finance-only reconciliation snapshot summary."""

    permission_classes = [IsFinanceReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Finance reconciliation summaries",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = FinanceReportQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return Response(
            {
                "results": (
                    FinanceReportingService.get_reconciliation_summaries(
                        year=serializer.validated_data.get("year"),
                        month=serializer.validated_data.get("month"),
                    )
                )
            }
        )


class PublicationAnalyticsAPIView(APIView):
    """Committee-only publication governance analytics."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Publication analytics",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = DateRangeQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return Response(
            PublicationReportingService.get_summary(
                **serializer.validated_data
            )
        )


class CertificateAnalyticsAPIView(APIView):
    """Committee-only certificate analytics."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Certificate analytics",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = DateRangeQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return Response(
            CertificateReportingService.get_summary(
                **serializer.validated_data
            )
        )


class ApprovalPendingAPIView(APIView):
    """Committee-only pending approvals report."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Pending approval report",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        return Response(
            {"results": ApprovalReportingService.get_pending_approvals()}
        )


class ApprovalSummaryAPIView(APIView):
    """Committee-only approval governance summary."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Approval governance summary",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = DateRangeQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return Response(
            ApprovalReportingService.get_summary(**serializer.validated_data)
        )
