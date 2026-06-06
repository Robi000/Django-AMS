from __future__ import annotations

from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.approvals.models import ApprovalVote
from apps.approvals.services import vote_submission_service
from apps.certificates.services import CertificateService
from apps.core.choices import MembershipStatus
from apps.documents.models import DocumentVisibilityLevel
from apps.documents.services import DocumentService
from apps.finance.models import ExpenseStatus
from apps.finance.services import ExpenseService
from apps.members import services as membership_services
from apps.publications import services as publication_services
from apps.publications.models import PublicationStatus
from tests.factories.documents_factories import DocumentCategoryFactory
from tests.factories.members_factories import MembershipTypeFactory

pytestmark = [pytest.mark.django_db, pytest.mark.api, pytest.mark.slow]


def test_full_membership_lifecycle(user, committee_user):
    application = membership_services.submit_membership_application(
        applicant=user,
        membership_type=MembershipTypeFactory(),
        professional_background="Integrated lifecycle.",
    )
    application.status = MembershipStatus.APPROVED
    application.save(update_fields=["status", "updated_at"])

    member = membership_services.activate_member_from_application(
        application=application,
        activated_by=committee_user,
    )

    assert member.user == user
    assert member.status == MembershipStatus.ACTIVE


def test_full_finance_approval_lifecycle(
    finance_user,
    president_user,
    accountant_user,
    expense_category,
    bank_account,
):
    expense = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Integrated Supplier",
        amount=Decimal("100.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Integrated finance flow.",
    )
    for voter in (president_user, finance_user, accountant_user):
        vote_submission_service(
            approval_request=expense.approval_records.get().approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )
    expense.refresh_from_db()

    assert expense.status == ExpenseStatus.FINALIZED


def test_full_publication_governance_lifecycle(
    regular_member, committee_users
):
    publication = publication_services.create_publication(
        author_user=regular_member.user,
        title="Integrated Publication",
        abstract="Abstract.",
        content="Content.",
    )
    publication_services.submit_publication(
        publication=publication,
        submitted_by=regular_member.user,
    )
    for voter in committee_users[:3]:
        vote_submission_service(
            approval_request=publication.approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )
    publication.refresh_from_db()

    assert publication.status == PublicationStatus.PUBLISHED


def test_certificate_verification_flow(api_client, user, committee_user):
    certificate = CertificateService.issue_certificate(
        user=user,
        issued_by=committee_user,
        certificate_title="Integrated Certificate",
        issued_for="Integrated verification.",
    )

    response = api_client.get(
        reverse(
            "certificate-verify",
            kwargs={"version": "v1", "qr_token": certificate.qr_token},
        )
    )

    assert response.status_code == 200
    assert response.json()["is_valid"] is True


def test_document_approval_and_secure_download_lifecycle(
    api_client, committee_user
):
    document = DocumentService.create_document(
        actor=committee_user,
        title="Integrated Document",
        category=DocumentCategoryFactory(),
        uploaded_file=SimpleUploadedFile(
            "integrated.pdf",
            b"%PDF-1.4\nintegrated",
            content_type="application/pdf",
        ),
        requires_approval=False,
        visibility_level=DocumentVisibilityLevel.COMMITTEE_ONLY,
    )
    api_client.force_authenticate(committee_user)

    response = api_client.get(
        reverse(
            "document-download", kwargs={"version": "v1", "pk": document.id}
        )
    )

    assert response.status_code == 200
    assert response.streaming is True
    response.close()
