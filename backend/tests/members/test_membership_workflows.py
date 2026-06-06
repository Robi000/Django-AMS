from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.core.choices import MembershipStatus
from apps.members import services
from apps.members.models import (
    Member,
    MemberDocument,
    MembershipStatusHistory,
    PaymentStatus,
)
from tests.factories.members_factories import (
    HonoraryMembershipTypeFactory,
    MembershipApplicationFactory,
    MembershipTypeFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.governance]


def test_application_submission_attaches_documents_and_approval(user):
    membership_type = MembershipTypeFactory()
    upload = SimpleUploadedFile(
        "id.pdf",
        b"%PDF-1.4\nmembership document",
        content_type="application/pdf",
    )

    application = services.submit_membership_application(
        applicant=user,
        membership_type=membership_type,
        professional_background="Conservation research.",
        documents=[{"document_type": "ID", "file": upload}],
        created_by=user,
    )

    assert application.status == MembershipStatus.APPLIED
    assert application.approval_requests.exists()
    assert MemberDocument.objects.filter(application=application).count() == 1


def test_member_activation_suspension_expiration_and_renewal(committee_user):
    application = MembershipApplicationFactory(
        status=MembershipStatus.APPROVED
    )

    member = services.activate_member_from_application(
        application=application,
        activated_by=committee_user,
    )
    services.suspend_member(
        member=member,
        reason="Governance suspension.",
        changed_by=committee_user,
    )
    member.expiry_date = timezone.localdate() - timedelta(days=1)
    member.status = MembershipStatus.ACTIVE
    member.save(update_fields=["expiry_date", "status", "updated_at"])
    expired_count = services.process_expired_members()
    renewal = services.renew_membership(
        member=member,
        months=12,
        amount_due=Decimal("100.00"),
        changed_by=committee_user,
    )
    member.refresh_from_db()

    assert Member.objects.filter(user=application.applicant).count() == 1
    assert expired_count == 1
    assert renewal.member == member
    assert member.status == MembershipStatus.ACTIVE
    assert MembershipStatusHistory.objects.filter(member=member).count() >= 4


def test_honorary_membership_bypasses_payment(committee_user):
    application = MembershipApplicationFactory(
        membership_type=HonoraryMembershipTypeFactory(),
        status=MembershipStatus.APPROVED,
    )

    member = services.activate_member_from_application(
        application=application,
        activated_by=committee_user,
    )

    assert member.payment_status == PaymentStatus.NOT_REQUIRED


def test_one_user_cannot_activate_two_memberships(committee_user):
    application = MembershipApplicationFactory(
        status=MembershipStatus.APPROVED
    )
    services.activate_member_from_application(
        application=application,
        activated_by=committee_user,
    )
    second_application = MembershipApplicationFactory(
        applicant=application.applicant,
        status=MembershipStatus.APPROVED,
    )

    with pytest.raises(ValidationError):
        services.activate_member_from_application(
            application=second_application,
            activated_by=committee_user,
        )
