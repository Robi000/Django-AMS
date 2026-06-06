from __future__ import annotations

from datetime import date

from django.db.models import Count

from apps.certificates.models import (
    Certificate,
    CertificateStatus,
    CertificateVerificationLog,
)


class CertificateReportingService:
    """Certificate issuance and public verification analytics."""

    @staticmethod
    def get_certificate_totals(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        queryset = _certificates(start_date=start_date, end_date=end_date)
        return {
            "issued": queryset.count(),
            "active": queryset.filter(status=CertificateStatus.ACTIVE).count(),
            "revoked": queryset.filter(
                status=CertificateStatus.REVOKED,
            ).count(),
            "expired": queryset.filter(
                status=CertificateStatus.EXPIRED,
            ).count(),
        }

    @staticmethod
    def get_type_breakdown() -> list[dict]:
        return list(
            Certificate.objects.values("certificate_title")
            .annotate(total=Count("id"))
            .order_by("-total", "certificate_title")
        )

    @staticmethod
    def get_verification_statistics(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        logs = CertificateVerificationLog.objects.select_related(
            "certificate",
        )
        if start_date:
            logs = logs.filter(accessed_at__date__gte=start_date)
        if end_date:
            logs = logs.filter(accessed_at__date__lte=end_date)
        return {
            "total_verifications": logs.count(),
            "by_result": list(
                logs.values("verification_result")
                .annotate(total=Count("id"))
                .order_by("verification_result")
            ),
            "suspicious_sources": list(
                logs.values("ip_address")
                .annotate(total=Count("id"))
                .filter(total__gte=10)
                .order_by("-total")[:20]
            ),
        }

    @staticmethod
    def get_summary(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        return {
            "totals": CertificateReportingService.get_certificate_totals(
                start_date=start_date,
                end_date=end_date,
            ),
            "type_breakdown": (
                CertificateReportingService.get_type_breakdown()
            ),
            "verification_statistics": (
                CertificateReportingService.get_verification_statistics(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
        }


def _certificates(
    *,
    start_date: date | None = None,
    end_date: date | None = None,
):
    queryset = Certificate.objects.select_related("user", "member")
    if start_date:
        queryset = queryset.filter(issued_date__date__gte=start_date)
    if end_date:
        queryset = queryset.filter(issued_date__date__lte=end_date)
    return queryset
