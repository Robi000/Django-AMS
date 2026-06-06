from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core.choices import ApprovalStatus
from apps.core.models import TimeStampedModel, UUIDPrimaryKeyModel


class ApprovalRule(UUIDPrimaryKeyModel, TimeStampedModel):
    """Configurable governance rule for an approvable action."""

    class ActionType(models.TextChoices):
        MEMBERSHIP_APPLICATION = (
            "membership_application",
            "Membership Application",
        )
        FINANCE_TRANSACTION = "finance_transaction", "Finance Transaction"
        DOCUMENT_APPROVAL = "document_approval", "Document Approval"
        DOCUMENT_REVIEW = "document_review", "Document Review"
        CERTIFICATE_ISSUANCE = "certificate_issuance", "Certificate Issuance"
        PUBLICATION_REVIEW = "publication_review", "Publication Review"
        GENERIC = "generic", "Generic"

    class RuleType(models.TextChoices):
        MAJORITY = "majority", "Majority"
        UNANIMOUS = "unanimous", "Unanimous"
        POSITION_BASED = "position_based", "Position Based"
        SINGLE = "single", "Single Approver"

    name = models.CharField(max_length=150)
    action_type = models.CharField(
        max_length=64,
        choices=ActionType.choices,
        db_index=True,
    )
    rule_type = models.CharField(
        max_length=32,
        choices=RuleType.choices,
        default=RuleType.MAJORITY,
    )
    required_approvals = models.PositiveSmallIntegerField(default=3)
    required_positions = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["action_type", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["action_type"],
                condition=Q(is_active=True),
                name="appr_rule_active_action_uniq",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.action_type})"

    def clean(self) -> None:
        """Validate rule configuration."""
        super().clean()
        if self.required_approvals < 1:
            raise ValidationError(
                {"required_approvals": "At least one approval is required."}
            )
        if not isinstance(self.required_positions, list):
            raise ValidationError(
                {"required_positions": "Required positions must be a list."}
            )


class ApprovalRequest(UUIDPrimaryKeyModel, TimeStampedModel):
    """Generic approval request that can point at any domain object."""

    rule = models.ForeignKey(
        ApprovalRule,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="requests",
    )
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.PROTECT,
        related_name="approval_requests",
    )
    object_id = models.CharField(max_length=64)
    content_object = GenericForeignKey("content_type", "object_id")
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approval_requests",
    )
    status = models.CharField(
        max_length=24,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        db_index=True,
    )
    action_type = models.CharField(
        max_length=64,
        choices=ApprovalRule.ActionType.choices,
        db_index=True,
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["content_type", "object_id"],
                name="approval_target_idx",
            ),
            models.Index(
                fields=["status", "action_type"],
                name="approval_status_action_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.action_type} approval for {self.content_object}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Prevent changes to the target once a request exists."""
        if self.pk and not self._state.adding:
            original = (
                type(self)
                .objects.only("content_type_id", "object_id")
                .get(pk=self.pk)
            )
            if (
                original.content_type_id != self.content_type_id
                or original.object_id != self.object_id
            ):
                raise ValidationError(
                    "Approval request target references are immutable."
                )
        super().save(*args, **kwargs)


class ApprovalVote(UUIDPrimaryKeyModel):
    """Immutable vote cast by a governance actor."""

    class Decision(models.TextChoices):
        APPROVE = "approve", "Approve"
        REJECT = "reject", "Reject"
        ABSTAIN = "abstain", "Abstain"

    approval_request = models.ForeignKey(
        ApprovalRequest,
        on_delete=models.CASCADE,
        related_name="votes",
    )
    voter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approval_votes",
    )
    decision = models.CharField(max_length=16, choices=Decision.choices)
    committee_position = models.CharField(max_length=32, blank=True)
    comments = models.TextField(blank=True)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["timestamp"]
        constraints = [
            models.UniqueConstraint(
                fields=["approval_request", "voter"],
                name="appr_vote_user_req_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["approval_request", "decision"],
                name="appr_vote_req_dec_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.voter} {self.decision} {self.approval_request_id}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and not self._state.adding:
            raise ValidationError("Approval votes are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError("Approval votes are immutable.")


class ApprovalOutcome(UUIDPrimaryKeyModel):
    """Final resolution for an approval request."""

    approval_request = models.OneToOneField(
        ApprovalRequest,
        on_delete=models.CASCADE,
        related_name="outcome",
    )
    final_status = models.CharField(
        max_length=24,
        choices=ApprovalStatus.choices,
        db_index=True,
    )
    resolved_at = models.DateTimeField(default=timezone.now, db_index=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resolved_approval_outcomes",
    )
    outcome_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-resolved_at"]

    def __str__(self) -> str:
        return f"{self.approval_request_id}: {self.final_status}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and not self._state.adding:
            raise ValidationError("Approval outcomes are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError("Approval outcomes are immutable.")


class ApprovalAuditTrail(UUIDPrimaryKeyModel):
    """Append-only audit trail for approval engine events."""

    class Action(models.TextChoices):
        CREATED = "created", "Created"
        VOTED = "voted", "Voted"
        RESOLVED = "resolved", "Resolved"
        REJECTED = "rejected", "Rejected"

    approval_request = models.ForeignKey(
        ApprovalRequest,
        on_delete=models.CASCADE,
        related_name="audit_trail",
    )
    action = models.CharField(max_length=32, choices=Action.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approval_audit_events",
    )
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(
                fields=["approval_request", "timestamp"],
                name="appr_audit_req_time_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.action} on {self.approval_request_id}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and not self._state.adding:
            raise ValidationError("Approval audit events are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError("Approval audit events are immutable.")


APPROVAL_VOTE_DECISION_CHOICES = ApprovalVote.Decision.choices
