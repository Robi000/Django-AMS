from __future__ import annotations

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone
from freezegun import freeze_time

from apps.certificates.models import (
    CertificateVerificationLog,
    VerificationResult,
)
from apps.certificates.services import CertificateService

pytestmark = [pytest.mark.django_db, pytest.mark.api]


def test_certificate_issuance_generates_unique_qr_token(user, committee_user):
    certificate = CertificateService.issue_certificate(
        user=user,
        issued_by=committee_user,
        certificate_title="Environmental Membership Certificate",
        issued_for="Active membership.",
    )

    assert certificate.certificate_code.startswith("CERT-")
    assert certificate.qr_token
    assert certificate.qr_image.name


def test_public_verification_endpoint_logs_valid_request(
    api_client, user, committee_user
):
    certificate = CertificateService.issue_certificate(
        user=user,
        issued_by=committee_user,
        certificate_title="Environmental Membership Certificate",
        issued_for="Active membership.",
    )

    response = api_client.get(
        reverse(
            "certificate-verify",
            kwargs={"version": "v1", "qr_token": certificate.qr_token},
        )
    )

    assert response.status_code == 200
    assert response.json()["is_valid"] is True
    assert CertificateVerificationLog.objects.filter(
        certificate=certificate,
        verification_result=VerificationResult.VALID,
    ).exists()


def test_revoked_certificate_still_verifies_as_revoked(user, committee_user):
    certificate = CertificateService.issue_certificate(
        user=user,
        issued_by=committee_user,
        certificate_title="Environmental Membership Certificate",
        issued_for="Active membership.",
    )
    CertificateService.revoke_certificate(
        certificate=certificate,
        revoked_by=committee_user,
        reason="Governance revocation.",
    )

    result = CertificateService.verify_certificate(
        qr_token=certificate.qr_token
    )

    assert result["is_valid"] is False
    assert result["verification_result"] == VerificationResult.REVOKED


def test_expired_certificate_evaluates_as_expired(user, committee_user):
    issued_at = timezone.now()
    with freeze_time(issued_at):
        certificate = CertificateService.issue_certificate(
            user=user,
            issued_by=committee_user,
            certificate_title="Training Certificate",
            issued_for="Training participation.",
            expiry_date=issued_at + timedelta(days=1),
        )

    with freeze_time(issued_at + timedelta(days=2)):
        result = CertificateService.verify_certificate(
            qr_token=certificate.qr_token
        )

    assert result["verification_result"] == VerificationResult.EXPIRED


def test_issued_certificate_core_facts_are_immutable(user, committee_user):
    certificate = CertificateService.issue_certificate(
        user=user,
        issued_by=committee_user,
        certificate_title="Immutable Certificate",
        issued_for="Immutable purpose.",
    )
    certificate.full_name = "Changed Name"

    with pytest.raises(ValidationError):
        certificate.save()
