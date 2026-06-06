from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CommitteeProfile, User
from apps.certificates.models import (
    Certificate,
    CertificateAuditLog,
    CertificateRevocation,
    CertificateStatus,
    CertificateVerificationLog,
    VerificationResult,
)
from apps.certificates.services import CertificateService
from apps.members.models import Member, MembershipType


@pytest.fixture()
def membership_type():
    return MembershipType.objects.create(
        name=MembershipType.Type.REGULAR,
        fee_amount=Decimal("100.00"),
        validity_period_months=12,
    )


def make_user(email: str) -> User:
    return User.objects.create_user(email=email, password="StrongerPass123!")


def make_committee_user(email: str, position: str = "secretary") -> User:
    user = make_user(email)
    CommitteeProfile.objects.create(user=user, position=position)
    user.refresh_from_db()
    return user


def make_member(
    email: str,
    membership_type: MembershipType,
) -> tuple[User, Member]:
    user = make_user(email)
    member = Member.objects.create(
        user=user,
        membership_type=membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )
    return user, member


def issue_test_certificate(user: User, committee: User) -> Certificate:
    return CertificateService.issue_certificate(
        user=user,
        issued_by=committee,
        certificate_title="Environmental Membership Certificate",
        issued_for="Active association membership verification.",
        expiry_date=timezone.now() + timedelta(days=365),
        base_url="https://ams.example.test",
    )


@pytest.mark.django_db
def test_certificate_issuance_generates_code_token_and_qr(membership_type):
    committee = make_committee_user("cert-issuer@example.com")
    member_user, member = make_member(
        "cert-member@example.com",
        membership_type,
    )

    certificate = issue_test_certificate(member_user, committee)

    assert certificate.certificate_code.startswith(
        f"CERT-{timezone.localdate().year}-"
    )
    assert certificate.qr_token
    assert certificate.qr_image.name.startswith("certificates/qr/")
    assert certificate.user == member_user
    assert certificate.member == member
    assert certificate.issued_by == committee
    assert certificate.status == CertificateStatus.ACTIVE
    assert CertificateAuditLog.objects.filter(
        certificate=certificate,
        actor=committee,
        action=CertificateAuditLog.Action.ISSUED,
    ).exists()


@pytest.mark.django_db
def test_qr_tokens_are_unique_for_multiple_issuances(membership_type):
    committee = make_committee_user("cert-unique-issuer@example.com")
    first_user, _first_member = make_member(
        "cert-unique-one@example.com",
        membership_type,
    )
    second_user, _second_member = make_member(
        "cert-unique-two@example.com",
        membership_type,
    )

    first = issue_test_certificate(first_user, committee)
    second = issue_test_certificate(second_user, committee)

    assert first.qr_token != second.qr_token
    assert first.certificate_code != second.certificate_code


@pytest.mark.django_db
def test_certificate_immutable_fields_cannot_change(membership_type):
    committee = make_committee_user("cert-immutable-issuer@example.com")
    member_user, _member = make_member(
        "cert-immutable-member@example.com",
        membership_type,
    )
    certificate = issue_test_certificate(member_user, committee)

    certificate.full_name = "Changed Name"

    with pytest.raises(ValidationError):
        certificate.save()

    with pytest.raises(ValidationError):
        certificate.delete()


@pytest.mark.django_db
def test_public_verification_endpoint_returns_valid_certificate(
    membership_type,
):
    committee = make_committee_user("cert-public-issuer@example.com")
    member_user, _member = make_member(
        "cert-public-member@example.com",
        membership_type,
    )
    certificate = issue_test_certificate(member_user, committee)
    client = APIClient()

    response = client.get(
        reverse(
            "certificate-verify",
            kwargs={"version": "v1", "qr_token": certificate.qr_token},
        ),
        HTTP_USER_AGENT="public-cert-agent",
        REMOTE_ADDR="127.0.0.3",
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["certificate_code"] == certificate.certificate_code
    assert payload["is_valid"] is True
    assert payload["status"] == CertificateStatus.ACTIVE
    assert CertificateVerificationLog.objects.filter(
        certificate=certificate,
        verification_result=VerificationResult.VALID,
    ).exists()


@pytest.mark.django_db
def test_invalid_qr_token_is_logged_as_not_found():
    client = APIClient()

    response = client.get(
        reverse(
            "certificate-verify",
            kwargs={"version": "v1", "qr_token": "missing-token"},
        ),
        HTTP_USER_AGENT="missing-cert-agent",
        REMOTE_ADDR="127.0.0.4",
    )

    assert response.status_code == 404
    assert (
        response.json()["verification_result"] == VerificationResult.NOT_FOUND
    )
    assert CertificateVerificationLog.objects.filter(
        certificate__isnull=True,
        verification_result=VerificationResult.NOT_FOUND,
    ).exists()


@pytest.mark.django_db
def test_revoked_certificate_verification_reports_revoked(membership_type):
    committee = make_committee_user("cert-revoke-issuer@example.com")
    member_user, _member = make_member(
        "cert-revoke-member@example.com",
        membership_type,
    )
    certificate = issue_test_certificate(member_user, committee)

    CertificateService.revoke_certificate(
        certificate=certificate,
        revoked_by=committee,
        reason="Incorrect issuance.",
    )

    result = CertificateService.verify_certificate(
        qr_token=certificate.qr_token
    )
    certificate.refresh_from_db()

    assert certificate.status == CertificateStatus.REVOKED
    assert result["is_valid"] is False
    assert result["status"] == CertificateStatus.REVOKED
    assert CertificateRevocation.objects.filter(
        certificate=certificate,
        reason="Incorrect issuance.",
    ).exists()
    assert CertificateAuditLog.objects.filter(
        certificate=certificate,
        actor=committee,
        action=CertificateAuditLog.Action.REVOKED,
    ).exists()


@pytest.mark.django_db
def test_expired_certificate_auto_evaluates_and_logs(membership_type):
    committee = make_committee_user("cert-expired-issuer@example.com")
    member_user, member = make_member(
        "cert-expired-member@example.com",
        membership_type,
    )
    certificate = Certificate.objects.create(
        certificate_code="CERT-2026-9999",
        user=member_user,
        member=member,
        full_name="Expired Member",
        certificate_title="Expired Certificate",
        issued_for="Historical testing.",
        issued_date=timezone.now() - timedelta(days=30),
        expiry_date=timezone.now() - timedelta(days=1),
        status=CertificateStatus.ACTIVE,
        qr_token="expired-token",
        issued_by=committee,
    )

    result = CertificateService.verify_certificate(qr_token="expired-token")
    certificate.refresh_from_db()

    assert result["is_valid"] is False
    assert result["status"] == CertificateStatus.EXPIRED
    assert certificate.status == CertificateStatus.EXPIRED
    assert CertificateVerificationLog.objects.filter(
        certificate=certificate,
        verification_result=VerificationResult.EXPIRED,
    ).exists()


@pytest.mark.django_db
def test_member_cannot_issue_certificate_via_service(membership_type):
    member_user, _member = make_member(
        "cert-member-no-issue@example.com",
        membership_type,
    )
    target_user = make_user("cert-target@example.com")

    with pytest.raises(PermissionDenied):
        CertificateService.issue_certificate(
            user=target_user,
            issued_by=member_user,
            certificate_title="Forbidden Certificate",
            issued_for="Should not issue.",
        )


@pytest.mark.django_db
def test_committee_can_issue_and_revoke_certificate_via_api(membership_type):
    committee = make_committee_user("cert-api-issuer@example.com")
    member_user, _member = make_member(
        "cert-api-member@example.com",
        membership_type,
    )
    client = APIClient()
    client.force_authenticate(committee)

    create_response = client.post(
        reverse("certificate-list", kwargs={"version": "v1"}),
        {
            "user_id": str(member_user.id),
            "certificate_title": "Environmental Membership Certificate",
            "issued_for": "API issuance test.",
            "expiry_date": (timezone.now() + timedelta(days=180)).isoformat(),
        },
        format="json",
    )

    certificate_id = create_response.json()["id"]
    revoke_response = client.post(
        reverse(
            "certificate-revoke",
            kwargs={"version": "v1", "pk": certificate_id},
        ),
        {"reason": "API revocation test."},
        format="json",
    )

    assert create_response.status_code == 201
    assert revoke_response.status_code == 200
    assert revoke_response.json()["status"] == CertificateStatus.REVOKED


@pytest.mark.django_db
def test_member_cannot_issue_certificate_via_api(membership_type):
    member_user, _member = make_member(
        "cert-api-forbidden-member@example.com",
        membership_type,
    )
    target_user = make_user("cert-api-forbidden-target@example.com")
    client = APIClient()
    client.force_authenticate(member_user)

    response = client.post(
        reverse("certificate-list", kwargs={"version": "v1"}),
        {
            "user_id": str(target_user.id),
            "certificate_title": "Forbidden Certificate",
            "issued_for": "Members cannot issue certificates.",
        },
        format="json",
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_my_certificates_returns_only_authenticated_user_records(
    membership_type,
):
    committee = make_committee_user("cert-my-issuer@example.com")
    first_user, _first_member = make_member(
        "cert-my-first@example.com",
        membership_type,
    )
    second_user, _second_member = make_member(
        "cert-my-second@example.com",
        membership_type,
    )
    first_certificate = issue_test_certificate(first_user, committee)
    second_certificate = issue_test_certificate(second_user, committee)
    client = APIClient()
    client.force_authenticate(first_user)

    response = client.get(reverse("certificate-my", kwargs={"version": "v1"}))

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 1
    assert payload["results"][0]["id"] == str(first_certificate.id)
    assert payload["results"][0]["id"] != str(second_certificate.id)
