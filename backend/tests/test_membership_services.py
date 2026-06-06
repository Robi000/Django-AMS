from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.accounts.models import User
from apps.core.choices import MembershipStatus
from apps.members.models import (
    Member,
    MemberDocument,
    MembershipApplication,
    MembershipRenewal,
    MembershipStatusHistory,
    MembershipType,
    PaymentStatus,
)
from apps.members.services import (
    activate_member_from_application,
    process_expired_members,
    renew_membership,
    submit_membership_application,
    suspend_member,
)


@pytest.fixture()
def regular_membership_type():
    return MembershipType.objects.create(
        name=MembershipType.Type.REGULAR,
        fee_amount=Decimal("100.00"),
        validity_period_months=12,
    )


@pytest.fixture()
def honorary_membership_type():
    return MembershipType.objects.create(
        name=MembershipType.Type.HONORARY,
        fee_amount=Decimal("0.00"),
        validity_period_months=24,
    )


@pytest.fixture()
def user():
    return User.objects.create_user(
        email="member-domain@example.com",
        password="StrongerPass123!",
    )


@pytest.mark.django_db
def test_application_submission_creates_application_and_documents(
    user,
    regular_membership_type,
):
    uploaded_file = SimpleUploadedFile("cv.pdf", b"sample")

    application = submit_membership_application(
        applicant=user,
        membership_type=regular_membership_type,
        professional_background="Environmental research",
        documents=[{"document_type": "CV", "file": uploaded_file}],
    )

    assert application.status == MembershipStatus.APPLIED
    assert MembershipApplication.objects.count() == 1
    assert MemberDocument.objects.filter(application=application).count() == 1


@pytest.mark.django_db
def test_member_activation_from_approved_application(
    user,
    regular_membership_type,
):
    application = submit_membership_application(
        applicant=user,
        membership_type=regular_membership_type,
    )
    application.status = MembershipStatus.APPROVED
    application.save(update_fields=["status", "updated_at"])

    member = activate_member_from_application(application=application)

    assert member.user == user
    assert member.status == MembershipStatus.ACTIVE
    assert member.member_number.startswith("MEM-")
    assert member.payment_status == PaymentStatus.PENDING
    assert MembershipStatusHistory.objects.filter(member=member).count() == 1


@pytest.mark.django_db
def test_honorary_activation_requires_no_payment(
    user, honorary_membership_type
):
    application = submit_membership_application(
        applicant=user,
        membership_type=honorary_membership_type,
    )
    application.status = MembershipStatus.APPROVED
    application.save(update_fields=["status", "updated_at"])

    member = activate_member_from_application(application=application)

    assert member.payment_status == PaymentStatus.NOT_REQUIRED


@pytest.mark.django_db
def test_activation_rejects_unapproved_application(
    user,
    regular_membership_type,
):
    application = submit_membership_application(
        applicant=user,
        membership_type=regular_membership_type,
    )

    with pytest.raises(ValidationError):
        activate_member_from_application(application=application)


@pytest.mark.django_db
def test_suspension_creates_status_history(user, regular_membership_type):
    member = Member.objects.create(
        user=user,
        membership_type=regular_membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )

    suspend_member(member=member, reason="Governance decision")

    member.refresh_from_db()
    assert member.status == MembershipStatus.SUSPENDED
    assert MembershipStatusHistory.objects.filter(
        member=member,
        new_status=MembershipStatus.SUSPENDED,
    ).exists()


@pytest.mark.django_db
def test_expiration_processing_marks_expired_members(
    user,
    regular_membership_type,
):
    member = Member.objects.create(
        user=user,
        membership_type=regular_membership_type,
        expiry_date=timezone.localdate() - timedelta(days=1),
        status=MembershipStatus.ACTIVE,
    )

    processed = process_expired_members()

    member.refresh_from_db()
    assert processed == 1
    assert member.status == MembershipStatus.EXPIRED


@pytest.mark.django_db
def test_renewal_extends_expiry_and_logs_history(
    user, regular_membership_type
):
    original_expiry = timezone.localdate() + timedelta(days=30)
    member = Member.objects.create(
        user=user,
        membership_type=regular_membership_type,
        expiry_date=original_expiry,
        status=MembershipStatus.EXPIRED,
    )

    renewal = renew_membership(member=member, months=12)

    member.refresh_from_db()
    assert isinstance(renewal, MembershipRenewal)
    assert member.expiry_date > original_expiry
    assert member.status == MembershipStatus.ACTIVE
    assert member.payment_status == PaymentStatus.PAID
    assert MembershipStatusHistory.objects.filter(member=member).exists()
