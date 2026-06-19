from __future__ import annotations

from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied
from django.urls import reverse
from django.utils import timezone

from apps.approvals.models import ApprovalStatus
from apps.certificates.models import CertificateStatus, VerificationResult
from apps.finance.services import IncomeService
from apps.publications.models import (
    PublicationReaction,
    PublicationStatus,
    ReactionType,
)
from apps.reports.services import (
    CertificateReportingService,
    DashboardService,
    ExportService,
    FinanceReportingService,
    MembershipReportingService,
    PublicationReportingService,
)
from tests.factories.approvals_factories import ApprovalRequestFactory
from tests.factories.certificates_factories import (
    CertificateFactory,
    VerificationLogFactory,
)
from tests.factories.finance_factories import ExpenseTransactionFactory
from tests.factories.members_factories import (
    MemberFactory,
    MembershipTypeFactory,
)
from tests.factories.publications_factories import (
    PublicationFactory,
    PublishedPublicationFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.api]


def test_membership_analytics_separate_free_members():
    MemberFactory()
    MemberFactory(
        membership_type=MembershipTypeFactory(
            name="Research Partner",
            fee_amount=Decimal("0.00"),
            requires_payment=False,
        )
    )

    totals = MembershipReportingService.get_member_totals()

    assert totals["total_members"] == 2
    assert totals["free_members"] == 1


def test_finance_report_uses_official_finalized_records(
    finance_user,
    income_category,
    bank_account,
):
    IncomeService.create_income(
        actor=finance_user,
        payer_name="Pending Report Donor",
        amount=Decimal("99.00"),
        category=income_category,
        bank_account=bank_account,
    )
    IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="Final Report Donor",
            amount=Decimal("25.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )

    totals = FinanceReportingService.get_finance_totals()

    assert totals["total_income"] == Decimal("25.00")
    assert totals["income_count"] == 1


def test_dashboard_summary_and_csv_export(api_client, committee_user):
    MemberFactory()
    api_client.force_authenticate(committee_user)

    dashboard_response = api_client.get(
        reverse("reports-dashboard-executive", kwargs={"version": "v1"})
    )
    export_response = api_client.get(
        reverse("reports-csv-export", kwargs={"version": "v1"}),
        {"export_type": "membership"},
    )
    csv_text = "".join(
        chunk.decode() if isinstance(chunk, bytes) else chunk
        for chunk in export_response.streaming_content
    )

    assert dashboard_response.status_code == 200
    assert dashboard_response.json()["members"]["total_members"] == 1
    assert export_response.status_code == 200
    assert "member_number,email,membership_type" in csv_text
    export_response.close()


def test_restricted_finance_export_blocks_secretary(committee_user):
    with pytest.raises(PermissionDenied):
        ExportService.build_export(
            export_type="finance",
            actor=committee_user,
        )


def test_dashboard_service_payload_is_compact():
    payload = DashboardService.membership_dashboard()

    assert set(payload) == {
        "totals",
        "expiring_memberships",
        "applications",
        "growth",
    }


def test_publication_and_certificate_reporting_services(
    regular_member,
):
    published = PublishedPublicationFactory(title="Top Publication")
    rejected = PublicationFactory(
        status=PublicationStatus.REJECTED,
        approval_status=ApprovalStatus.REJECTED,
    )
    PublicationReaction.objects.create(
        publication=published,
        member=regular_member,
        reaction_type=ReactionType.INSIGHTFUL,
    )
    CertificateFactory(certificate_title="Training Certificate")
    CertificateFactory(status=CertificateStatus.REVOKED)
    CertificateFactory(status=CertificateStatus.EXPIRED)
    VerificationLogFactory.create_batch(
        10,
        verification_result=VerificationResult.VALID,
        ip_address="10.0.0.9",
    )

    publication_summary = PublicationReportingService.get_summary()
    certificate_summary = CertificateReportingService.get_summary()

    assert publication_summary["totals"]["published"] == 1
    assert publication_summary["totals"]["rejected"] == 1
    assert publication_summary["engagement"]["total_reactions"] == 1
    assert (
        publication_summary["engagement"]["top_publications"][0]["title"]
        == published.title
    )
    assert rejected.status == PublicationStatus.REJECTED
    assert certificate_summary["totals"]["issued"] == 13
    assert certificate_summary["totals"]["revoked"] == 1
    assert (
        certificate_summary["verification_statistics"]["suspicious_sources"][
            0
        ]["ip_address"]
        == "10.0.0.9"
    )


def test_report_exports_cover_all_supported_types(
    committee_user,
    finance_user,
    income_category,
    expense_category,
    bank_account,
):
    MemberFactory()
    publication = PublishedPublicationFactory()
    certificate = CertificateFactory(issued_by=committee_user)
    ApprovalRequestFactory(requested_by=committee_user)
    finalized_income = IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="Export Donor",
            amount=Decimal("42.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )
    ExpenseTransactionFactory(
        bank_from=bank_account,
        category=expense_category,
        amount=Decimal("10.00"),
        status="finalized",
        finalized_at=timezone.now(),
        finalized_by=finance_user,
    )

    actors = {
        "membership": committee_user,
        "publication": committee_user,
        "certificate": committee_user,
        "approval": committee_user,
        "finance": finance_user,
    }

    for export_type, actor in actors.items():
        payload = ExportService.build_export(
            export_type=export_type,
            actor=actor,
            start_date=timezone.localdate(),
            end_date=timezone.localdate(),
        )
        csv_text = "".join(ExportService.stream_csv(payload))
        assert payload.metadata["export_type"] == export_type
        assert payload.metadata["generated_by"] == actor.email
        assert payload.filename.endswith(".csv")
        assert "," in csv_text

    assert publication.title
    assert certificate.certificate_code
    assert finalized_income.status == "finalized"


def test_secondary_report_api_endpoints(
    api_client,
    committee_user,
    finance_user,
):
    api_client.force_authenticate(committee_user)
    committee_endpoints = [
        "reports-membership-expiring",
        "reports-membership-renewals",
        "reports-publications-analytics",
        "reports-certificates-analytics",
        "reports-approvals-summary",
        "reports-dashboard-membership",
        "reports-dashboard-approvals",
        "reports-analytics-summary",
    ]
    for endpoint in committee_endpoints:
        response = api_client.get(reverse(endpoint, kwargs={"version": "v1"}))
        assert response.status_code == 200
    response = api_client.post(
        reverse("reports-cache-refresh", kwargs={"version": "v1"}),
        {"namespace": "reports:"},
        format="json",
    )
    assert response.status_code == 200

    api_client.force_authenticate(finance_user)
    finance_endpoints = [
        "reports-finance-balance-movement",
        "reports-finance-reconciliation",
    ]
    for endpoint in finance_endpoints:
        response = api_client.get(reverse(endpoint, kwargs={"version": "v1"}))
        assert response.status_code == 200
