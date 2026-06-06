from __future__ import annotations

import secrets
from typing import Any

from django.conf import settings
from django.core.exceptions import (
    ObjectDoesNotExist,
    PermissionDenied,
    ValidationError,
)
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.core.utils.qr import generate_certificate_qr_png_content

from .models import (
    Certificate,
    CertificateAuditLog,
    CertificateRevocation,
    CertificateStatus,
    CertificateVerificationLog,
    VerificationResult,
)
from .permissions import can_manage_certificates
from .signals import certificate_issued, certificate_revoked


def _request_ip(request) -> str | None:
    """Extract the client IP address from a request."""
    if request is None:
        return None

    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _request_user_agent(request) -> str:
    """Extract the user-agent from a request."""
    if request is None:
        return ""
    return request.META.get("HTTP_USER_AGENT", "")


class CertificateService:
    """Service layer for certificate issuance and public verification."""

    @staticmethod
    def _require_committee_authority(user) -> None:
        """Require active committee authority for lifecycle changes."""
        if not can_manage_certificates(user):
            raise PermissionDenied(
                "Only executive committee users can manage certificates."
            )

    @staticmethod
    def _snapshot_full_name(user) -> str:
        """Return an immutable full-name snapshot for certificate history."""
        profile = getattr(user, "profile", None)
        if profile is not None:
            full_name = f"{profile.first_name} {profile.last_name}".strip()
            if full_name:
                return full_name

        get_full_name = getattr(user, "get_full_name", None)
        if callable(get_full_name):
            full_name = get_full_name()
            if full_name:
                return full_name
        return getattr(user, "email", "")

    @staticmethod
    def _member_for_user(user):
        """Return a member profile for a user when one exists."""
        try:
            return getattr(user, "member")
        except ObjectDoesNotExist:
            return None

    @staticmethod
    def _next_certificate_code() -> str:
        """Generate a unique yearly human-readable certificate code."""
        year = timezone.localdate().year
        prefix = f"CERT-{year}-"
        last_code = (
            Certificate.objects.select_for_update()
            .filter(certificate_code__startswith=prefix)
            .order_by("-certificate_code")
            .values_list("certificate_code", flat=True)
            .first()
        )
        sequence = 1
        if last_code:
            try:
                sequence = int(last_code.rsplit("-", 1)[1]) + 1
            except (IndexError, ValueError):
                sequence = (
                    Certificate.objects.filter(
                        certificate_code__startswith=prefix
                    ).count()
                    + 1
                )

        while True:
            code = f"{prefix}{sequence:04d}"
            if not Certificate.objects.filter(certificate_code=code).exists():
                return code
            sequence += 1

    @staticmethod
    def _generate_qr_token() -> str:
        """Generate a unique cryptographically secure QR token."""
        while True:
            token = secrets.token_urlsafe(32)
            if not Certificate.objects.filter(qr_token=token).exists():
                return token

    @staticmethod
    def _verification_url(
        *,
        qr_token: str,
        request=None,
        version: str | None = None,
        base_url: str | None = None,
    ) -> str:
        """Build the public verification URL encoded in the QR image."""
        api_version = (
            version
            or getattr(request, "version", None)
            or getattr(settings, "API_DEFAULT_VERSION", "v1")
        )
        path = reverse(
            "certificate-verify",
            kwargs={"version": api_version, "qr_token": qr_token},
        )
        if request is not None:
            return request.build_absolute_uri(path)

        root_url = (
            base_url
            or getattr(settings, "PUBLIC_BASE_URL", "")
            or "http://localhost:8000"
        )
        return f"{root_url.rstrip('/')}{path}"

    @classmethod
    @transaction.atomic
    def issue_certificate(
        cls,
        *,
        user,
        issued_by,
        certificate_title: str,
        issued_for: str,
        expiry_date=None,
        request=None,
        base_url: str | None = None,
    ) -> Certificate:
        """Issue a QR-verifiable certificate through committee authority."""
        cls._require_committee_authority(issued_by)
        if not getattr(user, "is_active", True):
            raise ValidationError(
                "Certificates cannot be issued to inactive users."
            )

        issued_date = timezone.now()
        if expiry_date and expiry_date <= issued_date:
            raise ValidationError(
                {"expiry_date": "Expiry date must be after issuance."}
            )

        certificate = Certificate.objects.create(
            certificate_code=cls._next_certificate_code(),
            user=user,
            member=cls._member_for_user(user),
            full_name=cls._snapshot_full_name(user),
            certificate_title=certificate_title,
            issued_for=issued_for,
            issued_date=issued_date,
            expiry_date=expiry_date,
            status=CertificateStatus.ACTIVE,
            qr_token=cls._generate_qr_token(),
            issued_by=issued_by,
        )
        verification_url = cls._verification_url(
            qr_token=certificate.qr_token,
            request=request,
            base_url=base_url,
        )
        qr_content = generate_certificate_qr_png_content(
            certificate_code=certificate.certificate_code,
            qr_token=certificate.qr_token,
            verification_url=verification_url,
        )
        certificate.qr_image.save(
            f"{certificate.certificate_code}.png",
            qr_content,
            save=True,
        )
        CertificateAuditLog.objects.create(
            certificate=certificate,
            action=CertificateAuditLog.Action.ISSUED,
            actor=issued_by,
            metadata={
                "certificate_code": certificate.certificate_code,
                "issued_for": certificate.issued_for,
            },
        )
        certificate_issued.send(
            sender=Certificate,
            certificate=certificate,
            actor=issued_by,
        )
        return certificate

    @classmethod
    @transaction.atomic
    def revoke_certificate(
        cls,
        *,
        certificate: Certificate,
        revoked_by,
        reason: str,
    ) -> Certificate:
        """Revoke a certificate while preserving public verifiability."""
        cls._require_committee_authority(revoked_by)
        if not reason.strip():
            raise ValidationError({"reason": "Revocation reason is required."})

        if certificate.status != CertificateStatus.REVOKED:
            certificate.status = CertificateStatus.REVOKED
            certificate.save(update_fields=["status", "updated_at"])

        CertificateRevocation.objects.get_or_create(
            certificate=certificate,
            defaults={
                "revoked_by": revoked_by,
                "reason": reason.strip(),
                "revoked_at": timezone.now(),
            },
        )
        CertificateAuditLog.objects.create(
            certificate=certificate,
            action=CertificateAuditLog.Action.REVOKED,
            actor=revoked_by,
            metadata={"reason": reason.strip()},
        )
        certificate_revoked.send(
            sender=Certificate,
            certificate=certificate,
            actor=revoked_by,
        )
        return certificate

    @staticmethod
    def _verification_result(certificate: Certificate) -> str:
        """Map certificate status to a public verification result."""
        effective_status = certificate.refresh_effective_status(save=True)
        if effective_status == CertificateStatus.REVOKED:
            return VerificationResult.REVOKED
        if effective_status == CertificateStatus.EXPIRED:
            return VerificationResult.EXPIRED
        return VerificationResult.VALID

    @classmethod
    @transaction.atomic
    def verify_certificate(
        cls,
        *,
        qr_token: str,
        request=None,
    ) -> dict[str, Any]:
        """Verify a certificate by QR token and log the attempt."""
        certificate = (
            Certificate.objects.select_related("user", "member")
            .filter(qr_token=qr_token)
            .first()
        )

        if certificate is None:
            CertificateVerificationLog.objects.create(
                certificate=None,
                ip_address=_request_ip(request),
                user_agent=_request_user_agent(request),
                verification_result=VerificationResult.NOT_FOUND,
            )
            return {
                "certificate_code": "",
                "full_name": "",
                "certificate_title": "",
                "issued_for": "",
                "issued_date": None,
                "expiry_date": None,
                "status": "NOT_FOUND",
                "is_valid": False,
                "verification_result": VerificationResult.NOT_FOUND,
            }

        result = cls._verification_result(certificate)
        CertificateVerificationLog.objects.create(
            certificate=certificate,
            ip_address=_request_ip(request),
            user_agent=_request_user_agent(request),
            verification_result=result,
        )
        return {
            "certificate_code": certificate.certificate_code,
            "full_name": certificate.full_name,
            "certificate_title": certificate.certificate_title,
            "issued_for": certificate.issued_for,
            "issued_date": certificate.issued_date,
            "expiry_date": certificate.expiry_date,
            "status": certificate.effective_status,
            "is_valid": result == VerificationResult.VALID,
            "verification_result": result,
        }
