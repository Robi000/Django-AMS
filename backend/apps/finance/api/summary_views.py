from __future__ import annotations

import calendar
from datetime import date

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.finance.services.finance_summary_service import FinanceSummaryService

from .permissions import FinancePermission
from .serializers import MonthlySummaryQuerySerializer


class MonthlySummaryAPIView(APIView):
    """Return operational monthly finance summary."""

    permission_classes = [FinancePermission]

    @extend_schema(
        tags=["Finance"],
        summary="Monthly finance summary",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        serializer = MonthlySummaryQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        bank_account = serializer.validated_data["bank_account"]
        year = serializer.validated_data["year"]
        month = serializer.validated_data["month"]
        start_date = date(year, month, 1)
        end_date = start_date.replace(day=calendar.monthrange(year, month)[1])
        return Response(
            FinanceSummaryService.get_monthly_financial_summary(
                bank_account=bank_account,
                start_date=start_date,
                end_date=end_date,
            )
        )
