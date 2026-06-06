from __future__ import annotations

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.approvals.models import ApprovalOutcome, ApprovalRule
from apps.approvals.services import create_approval_request
from apps.core.choices import ApprovalStatus, DocumentStatus
from apps.documents.models import (
    Document,
    DocumentApprovalRecord,
    DocumentAuditLog,
)
from apps.documents.signals import (
    document_approved,
    document_rejected,
    document_submitted_for_approval,
)

from .access_service import AccessService, audit_document_event


class DocumentApprovalService:
    """Approval workflow integration for controlled documents."""

    @staticmethod
    def _can_submit(user, document: Document) -> bool:
        return AccessService.is_committee(user) or AccessService.is_owner(
            user,
            document,
        )

    @classmethod
    @transaction.atomic
    def submit_for_approval(cls, document: Document, user):
        """Submit a document to the generic approval engine."""
        if document.is_deleted:
            raise ValidationError("Deleted documents cannot be approved.")
        if not cls._can_submit(user, document):
            raise PermissionDenied(
                "Only the document owner or committee can submit approval."
            )
        if document.status == DocumentStatus.APPROVED:
            raise ValidationError("Approved documents cannot be resubmitted.")

        pending = document.approval_records.filter(
            status=ApprovalStatus.PENDING,
            approval_request__status=ApprovalStatus.PENDING,
        ).first()
        if pending is not None:
            return pending.approval_request

        approval_request = create_approval_request(
            target=document,
            requested_by=user,
            action_type=ApprovalRule.ActionType.DOCUMENT_APPROVAL,
        )
        DocumentApprovalRecord.objects.create(
            document=document,
            approval_request=approval_request,
            status=ApprovalStatus.PENDING,
        )
        document.status = DocumentStatus.REVIEW
        document.save(update_fields=["status", "updated_at"])
        audit_document_event(
            document=document,
            action=DocumentAuditLog.Action.SUBMITTED_FOR_APPROVAL,
            actor=user,
            metadata={"approval_request_id": str(approval_request.id)},
        )
        audit_document_event(
            document=document,
            action=DocumentAuditLog.Action.APPROVAL_REQUESTED,
            actor=user,
            metadata={"approval_request_id": str(approval_request.id)},
        )
        document_submitted_for_approval.send(
            sender=Document,
            document=document,
            actor=user,
            approval_request=approval_request,
        )
        return approval_request

    @classmethod
    @transaction.atomic
    def apply_approval_outcome(cls, outcome: ApprovalOutcome) -> None:
        """Apply approval-engine outcome to the target document."""
        approval_request = outcome.approval_request
        if approval_request.action_type not in {
            ApprovalRule.ActionType.DOCUMENT_APPROVAL,
            ApprovalRule.ActionType.DOCUMENT_REVIEW,
        }:
            return

        document = approval_request.content_object
        if document is None or document._meta.label != "documents.Document":
            return

        record = DocumentApprovalRecord.objects.filter(
            approval_request=approval_request
        ).first()
        if outcome.final_status == ApprovalStatus.APPROVED:
            document.status = DocumentStatus.APPROVED
            document.save(update_fields=["status", "updated_at"])
            if document.current_version_id:
                document.versions.exclude(
                    pk=document.current_version_id
                ).update(is_active_version=False)
                document.current_version.is_active_version = True
                document.current_version.save(
                    update_fields=["is_active_version"]
                )
            if record is not None:
                record.status = ApprovalStatus.APPROVED
                record.approved_at = timezone.now()
                record.approved_by = outcome.resolved_by
                record.save(
                    update_fields=[
                        "status",
                        "approved_at",
                        "approved_by",
                    ]
                )
            audit_document_event(
                document=document,
                action=DocumentAuditLog.Action.APPROVED,
                actor=outcome.resolved_by,
                metadata={"approval_request_id": str(approval_request.id)},
            )
            document_approved.send(
                sender=Document,
                document=document,
                actor=outcome.resolved_by,
                approval_request=approval_request,
            )
            return

        if outcome.final_status == ApprovalStatus.REJECTED:
            document.status = DocumentStatus.DRAFT
            document.save(update_fields=["status", "updated_at"])
            if record is not None:
                record.status = ApprovalStatus.REJECTED
                record.save(update_fields=["status"])
            audit_document_event(
                document=document,
                action=DocumentAuditLog.Action.REJECTED,
                actor=outcome.resolved_by,
                metadata={"approval_request_id": str(approval_request.id)},
            )
            document_rejected.send(
                sender=Document,
                document=document,
                actor=outcome.resolved_by,
                approval_request=approval_request,
            )
