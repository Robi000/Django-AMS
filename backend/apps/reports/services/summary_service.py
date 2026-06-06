from __future__ import annotations

from datetime import date

from .approval_reporting_service import ApprovalReportingService
from .certificate_reporting_service import CertificateReportingService
from .finance_reporting_service import FinanceReportingService
from .membership_reporting_service import MembershipReportingService
from .publication_reporting_service import PublicationReportingService


class SummaryService:
    """Compact cross-domain summary used by high-level analytics screens."""

    @staticmethod
    def governance_summary(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        return {
            "membership": MembershipReportingService.get_member_totals(
                start_date=start_date,
                end_date=end_date,
            ),
            "finance": FinanceReportingService.get_finance_totals(
                start_date=start_date,
                end_date=end_date,
            ),
            "approvals": ApprovalReportingService.get_success_failure_rates(
                start_date=start_date,
                end_date=end_date,
            ),
            "publications": (
                PublicationReportingService.get_publication_totals(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "certificates": (
                CertificateReportingService.get_certificate_totals(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
        }
