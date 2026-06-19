from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.choices import MembershipStatus
from apps.core.models import (
    AuditModel,
    SoftDeleteModel,
    TimeStampedModel,
    UUIDPrimaryKeyModel,
)
from apps.core.utils.files import member_document_upload_path
from apps.core.utils.identifiers import generate_member_number
from apps.core.validators import (
    validate_document_extension,
    validate_file_extension,
    validate_file_size,
    validate_safe_upload_name,
)


class PaymentStatus(models.TextChoices):
    """Reusable payment states for membership workflows."""

    NOT_REQUIRED = "not_required", "Not Required"
    PENDING = "pending", "Pending"
    PAID = "paid", "Paid"
    FAILED = "failed", "Failed"
    REFUNDED = "refunded", "Refunded"


class RenewalStatus(models.TextChoices):
    """Lifecycle states for renewal records."""

    DRAFT = "draft", "Draft"
    PENDING = "pending", "Pending"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


class DocumentVerificationStatus(models.TextChoices):
    """Verification states for membership documents."""

    PENDING = "pending", "Pending"
    VERIFIED = "verified", "Verified"
    REJECTED = "rejected", "Rejected"


class MembershipType(
    UUIDPrimaryKeyModel,
    TimeStampedModel,
    SoftDeleteModel,
    AuditModel,
):
    """Configurable database-driven membership type."""

    name = models.CharField(max_length=255, unique=True, db_index=True)
    description = models.TextField(blank=True)
    fee_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    validity_period_months = models.PositiveSmallIntegerField(default=12)
    requires_payment = models.BooleanField(default=True, db_index=True)
    display_order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["display_order", "name"]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        """Enforce database-driven membership type rules."""
        super().clean()
        if not self.name or not self.name.strip():
            raise ValidationError({"name": "Membership type name is required."})
        self.name = self.name.strip()
        if self.fee_amount < Decimal("0.00"):
            raise ValidationError(
                {"fee_amount": "Fee amount cannot be negative."}
            )
        if self.validity_period_months < 1:
            raise ValidationError(
                {"validity_period_months": "Validity period must be greater than zero."}
            )
        if not self.requires_payment:
            self.fee_amount = Decimal("0.00")

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class MembershipApplication(
    UUIDPrimaryKeyModel,
    TimeStampedModel,
    SoftDeleteModel,
    AuditModel,
):
    """Application submitted by a user for association membership."""

    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="membership_applications",
    )
    membership_type = models.ForeignKey(
        MembershipType,
        on_delete=models.PROTECT,
        related_name="applications",
    )
    status = models.CharField(
        max_length=24,
        choices=MembershipStatus.choices,
        default=MembershipStatus.APPLIED,
        db_index=True,
    )
    professional_background = models.TextField(blank=True)
    submitted_at = models.DateTimeField(default=timezone.now, db_index=True)
    approval_requests = GenericRelation(
        "approvals.ApprovalRequest",
        content_type_field="content_type",
        object_id_field="object_id",
        related_query_name="membership_applications",
    )

    class Meta:
        ordering = ["-submitted_at"]
        indexes = [
            models.Index(
                fields=["applicant", "status"],
                name="members_applicant_status_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.applicant} - {self.membership_type}"


class Member(
    UUIDPrimaryKeyModel, TimeStampedModel, SoftDeleteModel, AuditModel
):
    """Activated association member linked one-to-one with a user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="member",
    )
    member_number = models.CharField(
        max_length=32,
        unique=True,
        default=generate_member_number,
        editable=False,
    )
    membership_type = models.ForeignKey(
        MembershipType,
        on_delete=models.PROTECT,
        related_name="members",
    )
    join_date = models.DateField(default=timezone.localdate, db_index=True)
    status = models.CharField(
        max_length=24,
        choices=MembershipStatus.choices,
        default=MembershipStatus.ACTIVE,
        db_index=True,
    )
    expiry_date = models.DateField(db_index=True)
    payment_status = models.CharField(
        max_length=16,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
    )

    class Meta:
        ordering = ["member_number"]
        indexes = [
            models.Index(
                fields=["status", "expiry_date"], name="mem_status_exp_idx"
            ),
        ]

    def __str__(self) -> str:
        return self.member_number


class MemberDocument(UUIDPrimaryKeyModel, TimeStampedModel, AuditModel):
    """Document collected for a membership application or active member."""

    member = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="documents",
    )
    application = models.ForeignKey(
        MembershipApplication,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="documents",
    )
    document_type = models.CharField(max_length=100)
    file = models.FileField(
        upload_to=member_document_upload_path,
        validators=[
            validate_file_size,
            validate_safe_upload_name,
            validate_file_extension,
            validate_document_extension,
        ],
    )
    verified_status = models.CharField(
        max_length=16,
        choices=DocumentVerificationStatus.choices,
        default=DocumentVerificationStatus.PENDING,
        db_index=True,
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["member", "verified_status"],
                name="mem_doc_member_status_idx",
            ),
            models.Index(
                fields=["application", "verified_status"],
                name="mem_doc_app_status_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.document_type} - {self.verified_status}"


class MembershipStatusHistory(UUIDPrimaryKeyModel):
    """Immutable audit trail of membership status transitions."""

    member = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    previous_status = models.CharField(
        max_length=24,
        choices=MembershipStatus.choices,
        blank=True,
    )
    new_status = models.CharField(
        max_length=24, choices=MembershipStatus.choices
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="membership_status_changes",
    )
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(
                fields=["member", "timestamp"],
                name="mem_history_member_time_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.member}: {self.previous_status} -> {self.new_status}"

    def save(self, *args, **kwargs) -> None:
        if self.pk and not self._state.adding:
            raise ValidationError("Membership status history is immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs) -> None:
        raise ValidationError("Membership status history is immutable.")


class MembershipRenewal(UUIDPrimaryKeyModel, TimeStampedModel, AuditModel):
    """Membership renewal record and payment state."""

    member = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        related_name="renewals",
    )
    renewal_period = models.CharField(max_length=32)
    period_start = models.DateField()
    period_end = models.DateField()
    amount_due = models.DecimalField(max_digits=12, decimal_places=2)
    payment_status = models.CharField(
        max_length=16,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
    )
    renewal_status = models.CharField(
        max_length=16,
        choices=RenewalStatus.choices,
        default=RenewalStatus.PENDING,
        db_index=True,
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["member", "renewal_status"],
                name="mem_renewal_member_status_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.member} renewal {self.renewal_period}"
