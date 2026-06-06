from __future__ import annotations

import json

from django.http import StreamingHttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.views import APIView

from apps.reports.permissions import IsCommitteeReporter
from apps.reports.services.export_service import ExportService

from .serializers import ExportQuerySerializer


class CSVExportAPIView(APIView):
    """Committee-governed CSV exports across reporting domains."""

    permission_classes = [IsCommitteeReporter]

    @extend_schema(
        tags=["Reports"],
        summary="Export governance reports as CSV",
        description=(
            "Stream permission-aware CSV exports for membership, finance, "
            "publication, certificate, and approval reporting. Finance "
            "exports "
            "remain restricted by finance governance permissions."
        ),
        responses={200: OpenApiTypes.BINARY},
    )
    def get(self, request, *args, **kwargs):
        serializer = ExportQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        payload = ExportService.build_export(
            actor=request.user,
            **serializer.validated_data,
        )
        response = StreamingHttpResponse(
            ExportService.stream_csv(payload),
            content_type="text/csv",
        )
        response["Content-Disposition"] = (
            f'attachment; filename="{payload.filename}"'
        )
        response["X-Report-Export-Type"] = payload.metadata["export_type"]
        response["X-Report-Generated-By"] = payload.metadata["generated_by"]
        response["X-Report-Generated-At"] = payload.metadata["generated_at"]
        response["X-Report-Filters"] = json.dumps(
            payload.metadata["filters"],
            default=str,
        )
        return response
