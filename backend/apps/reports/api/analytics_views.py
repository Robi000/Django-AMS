from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reports.permissions import IsCommitteeReporter
from apps.reports.services.analytics_service import AnalyticsService
from apps.reports.services.summary_service import SummaryService

from .serializers import CacheRefreshSerializer, DateRangeQuerySerializer


class GovernanceSummaryAPIView(APIView):
    """Compact cross-domain governance summary."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Cross-domain governance analytics summary",
        description=(
            "Return cached read-only analytics across membership, approvals, "
            "finance, publications, certificates, jobs, and documents for "
            "committee dashboard consumption."
        ),
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = DateRangeQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        data = AnalyticsService.cached_metric(
            namespace="analytics:governance-summary",
            params=serializer.validated_data,
            calculator=lambda: SummaryService.governance_summary(
                **serializer.validated_data
            ),
        )
        return Response(data)


class DashboardCacheRefreshAPIView(APIView):
    """Manual cache invalidation endpoint for governance users."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Refresh reporting cache",
        description=(
            "Invalidate reporting/dashboard cache entries for authorized "
            "committee users. Most clients should rely on normal cache expiry."
        ),
        request=CacheRefreshSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request, *args, **kwargs):
        serializer = CacheRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        namespace = serializer.validated_data.get("namespace") or "reports:"
        invalidated = AnalyticsService.invalidate_prefix(namespace)
        return Response({"invalidated": invalidated})
