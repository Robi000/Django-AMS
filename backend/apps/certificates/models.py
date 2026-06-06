from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel, UUIDPrimaryKeyModel
from apps.core.utils.files import certificate_qr_upload_path


class CertificateStatus(models.TextChoices):
    """Lifecycle states for QR-verifiable certificates."""

    ACTIVE = "active", "Active"
    REVOKED = "revoked", "Revoked"
    EXPIRED = "expired", "Expired"


class VerificationResult(models.TextChoices):
    """Public verification outcomes recorded in the audit log."""

    VALID = "valid", "Valid"
    REVOKED = "revoked", "Revoked"
    EXPIRED = "expired", "Expired"
    NOT_FOUND = "not_found", "Not Found"


class Certificate(UUIDPrimaryKeyModel, TimeStampedModel):
    """Single authoritative certificate record with QR verification."""

    IMMUTABLE_FIELDS = ("full_name", "issued_for", "issued_date")

    certificate_code = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="certificates",
    )
    member = models.ForeignKey(
        "members.Member",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="certificates",
    )
    full_name = models.CharField(max_length=255)
    certificate_title = models.CharField(max_length=255)
    issued_for = models.TextField()
    issued_date = models.DateTimeField(default=timezone.now, db_index=True)
    expiry_date = models.DateTimeField(null=True, blank=True, db_index=True)
    status = models.CharField(
        max_length=16,
        choices=CertificateStatus.choices,
        default=CertificateStatus.ACTIVE,
        db_index=True,
    )
    qr_token = models.CharField(max_length=96, unique=True, db_index=True)
    qr_image = models.ImageField(
        upload_to=certificate_qr_upload_path,
        blank=True,
    )
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="issued_certificates",
    )

    class Meta:
        ordering = ["-issued_date", "-created_at"]
        verbose_name = "certificate"
        verbose_name_plural = "certificates"
        indexes = [
            models.Index(
                fields=["user", "status"],
                name="cert_user_status_idx",
            ),
            models.Index(fields=["issued_date"], name="cert_issued_idx"),
            models.Index(fields=["expiry_date"], name="cert_expiry_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.certificate_code} - {self.full_name}"

    @property
    def is_expired(self) -> bool:
        """Return whether this certificate has passed its expiry date."""
        return bool(self.expiry_date and self.expiry_date <= timezone.now())

    @property
    def effective_status(self) -> str:
        """Return the current status after applying expiry rules."""
        if self.status == CertificateStatus.REVOKED:
            return CertificateStatus.REVOKED
        if self.is_expired:
            return CertificateStatus.EXPIRED
        return CertificateStatus.ACTIVE

    @property
    def is_valid(self) -> bool:
        """Return whether public verification should treat it as valid."""
        return self.effective_status == CertificateStatus.ACTIVE

    def refresh_effective_status(self, save: bool = True) -> str:
        """Persist automatic expiry when an active certificate has expired."""
        effective_status = self.effective_status
        if (
            save
            and self.status == CertificateStatus.ACTIVE
            and effective_status == CertificateStatus.EXPIRED
        ):
            self.status = CertificateStatus.EXPIRED
            self.save(update_fields=["status", "updated_at"])
        return effective_status

    def _validate_immutable_fields(self) -> None:
        """Reject changes to certificate facts after issuance."""
        if not self.pk or self._state.adding:
            return

        previous = (
            type(self)
            .objects.only(*self.IMMUTABLE_FIELDS)
            .filter(pk=self.pk)
            .first()
        )
        if previous is None:
            return

        errors: dict[str, str] = {}
        for field_name in self.IMMUTABLE_FIELDS:
            if getattr(previous, field_name) != getattr(self, field_name):
                errors[field_name] = "Issued certificate fields are immutable."
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Persist while protecting immutable certificate facts."""
        self._validate_immutable_fields()
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        """Prevent certificate deletion through model-level APIs."""
        raise ValidationError("Certificates must never be deleted.")


class CertificateVerificationLog(UUIDPrimaryKeyModel):
    """Append-only public certificate verification event."""

    certificate = models.ForeignKey(
        Certificate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verification_logs",
    )
    accessed_at = models.DateTimeField(default=timezone.now, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    verification_result = models.CharField(
        max_length=16,
        choices=VerificationResult.choices,
        db_index=True,
    )

    class Meta:
        ordering = ["-accessed_at"]
        verbose_name = "certificate verification log"
        verbose_name_plural = "certificate verification logs"
        indexes = [
            models.Index(
                fields=["certificate", "accessed_at"],
                name="cert_log_cert_time_idx",
            ),
            models.Index(
                fields=["verification_result"],
                name="cert_log_result_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.verification_result} at {self.accessed_at.isoformat()}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Keep verification events append-only."""
        if self.pk and not self._state.adding:
            raise ValidationError(
                "Certificate verification logs are immutable."
            )
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        """Prevent deletion through model-level APIs."""
        raise ValidationError("Certificate verification logs are immutable.")


class CertificateRevocation(UUIDPrimaryKeyModel):
    """Immutable revocation record attached to a certificate."""

    certificate = models.OneToOneField(
        Certificate,
        on_delete=models.PROTECT,
        related_name="revocation",
    )
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="certificate_revocations",
    )
    reason = models.TextField()
    revoked_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-revoked_at"]
        verbose_name = "certificate revocation"
        verbose_name_plural = "certificate revocations"
        indexes = [
            models.Index(
                fields=["certificate", "revoked_at"],
                name="cert_revoke_cert_idx",
            ),
            models.Index(
                fields=["revoked_by", "revoked_at"],
                name="cert_revoke_user_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"Revocation for {self.certificate_id}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Keep revocation records append-only."""
        if self.pk and not self._state.adding:
            raise ValidationError("Certificate revocations are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        """Prevent deletion through model-level APIs."""
        raise ValidationError("Certificate revocations are immutable.")


class CertificateAuditLog(UUIDPrimaryKeyModel):
    """Append-only lifecycle audit event for certificate changes."""

    class Action(models.TextChoices):
        ISSUED = "issued", "Issued"
        REVOKED = "revoked", "Revoked"

    certificate = models.ForeignKey(
        Certificate,
        on_delete=models.PROTECT,
        related_name="audit_logs",
    )
    action = models.CharField(
        max_length=16,
        choices=Action.choices,
        db_index=True,
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="certificate_audit_events",
    )
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "certificate audit log"
        verbose_name_plural = "certificate audit logs"
        indexes = [
            models.Index(
                fields=["certificate", "timestamp"],
                name="cert_audit_cert_idx",
            ),
            models.Index(
                fields=["action", "timestamp"],
                name="cert_audit_action_idx",
            ),
            models.Index(
                fields=["actor", "timestamp"],
                name="cert_audit_actor_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.action} for {self.certificate_id}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Keep certificate lifecycle audit events append-only."""
        if self.pk and not self._state.adding:
            raise ValidationError("Certificate audit logs are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        """Prevent deletion through model-level APIs."""
        raise ValidationError("Certificate audit logs are immutable.")
