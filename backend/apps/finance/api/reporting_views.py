from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.finance.services.monthly_closing_service import MonthlyClosingService
from apps.finance.services.reconciliation_service import ReconciliationService

from .permissions import FinancePermission
from .serializers import (
    MonthlyClosingSerializer,
    ReconciliationQuerySerializer,
)


class MonthlyClosingAPIView(APIView):
    """Close a finance month and create immutable snapshot."""

    permission_classes = [FinancePermission]

    @extend_schema(
        tags=["Finance"],
        summary="Close monthly finance period",
        request=MonthlyClosingSerializer,
        responses={201: OpenApiTypes.OBJECT},
    )
    def post(self, request, *args, **kwargs):
        serializer = MonthlyClosingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = MonthlyClosingService.close_month(
            bank_account=serializer.validated_data["bank_account"],
            year=serializer.validated_data["year"],
            month=serializer.validated_data["month"],
            actor=request.user,
        )
        snapshot = result.snapshot
        return Response(
            {
                "snapshot_id": str(snapshot.id),
                "period_year": snapshot.period_year,
                "period_month": snapshot.period_month,
                "opening_balance": snapshot.opening_balance,
                "total_income": snapshot.total_income,
                "total_expense": snapshot.total_expense,
                "total_adjustments": snapshot.total_adjustments,
                "closing_balance": snapshot.closing_balance,
                "reconciliation": result.reconciliation,
            },
            status=status.HTTP_201_CREATED,
        )


class ReconciliationAPIView(APIView):
    """Return reconciliation status and discrepancy details."""

    permission_classes = [FinancePermission]

    @extend_schema(
        tags=["Finance"],
        summary="Generate reconciliation report",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = ReconciliationQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return Response(
            ReconciliationService.generate_reconciliation_report(
                snapshot=serializer.validated_data["snapshot"],
            )
        )
