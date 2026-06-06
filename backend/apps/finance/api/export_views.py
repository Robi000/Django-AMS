from __future__ import annotations

from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.views import APIView

from apps.finance.services.finance_export_service import FinanceExportService

from .permissions import FinancePermission
from .serializers import FinanceExportQuerySerializer


class FinanceCSVExportAPIView(APIView):
    """Secure CSV export endpoint for finance records."""

    permission_classes = [FinancePermission]

    @extend_schema(
        tags=["Finance"],
        summary="Export finance data as CSV",
        responses={200: OpenApiTypes.BINARY},
    )
    def get(self, request, *args, **kwargs):
        serializer = FinanceExportQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        export_type = data["export_type"]

        if export_type == "income":
            content = FinanceExportService.export_income(
                actor=request.user,
                start_date=data["start_date"],
                end_date=data["end_date"],
            )
        elif export_type == "expenses":
            content = FinanceExportService.export_expenses(
                actor=request.user,
                start_date=data["start_date"],
                end_date=data["end_date"],
            )
        elif export_type == "monthly_summary":
            content = FinanceExportService.export_monthly_summary(
                actor=request.user,
                bank_account=data["bank_account"],
                start_date=data["start_date"],
                end_date=data["end_date"],
            )
        elif export_type == "reconciliation":
            content = FinanceExportService.export_reconciliation(
                actor=request.user,
                snapshot=data["snapshot"],
            )
        else:
            content = FinanceExportService.export_membership_payments(
                actor=request.user,
                start_date=data["start_date"],
                end_date=data["end_date"],
            )

        response = HttpResponse(content, content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="finance-{export_type}.csv"'
        )
        return response
