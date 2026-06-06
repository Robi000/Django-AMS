from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import Signal, receiver

from apps.approvals.models import ApprovalOutcome

document_created = Signal()
document_submitted_for_approval = Signal()
document_version_uploaded = Signal()
document_approved = Signal()
document_rejected = Signal()
document_downloaded = Signal()


@receiver(post_save, sender=ApprovalOutcome)
def apply_document_approval_outcome(
    sender,
    instance: ApprovalOutcome,
    created: bool,
    **kwargs,
) -> None:
    """Delegate approval outcomes to the document approval service."""
    if not created:
        return

    from apps.documents.services import DocumentApprovalService

    DocumentApprovalService.apply_approval_outcome(instance)


@receiver(document_created)
def handle_document_created(sender, document, actor=None, **kwargs):
    """Placeholder for future notifications on document creation."""
    return None


@receiver(document_submitted_for_approval)
def handle_document_submitted(sender, document, actor=None, **kwargs):
    """Placeholder for future committee approval notifications."""
    return None


@receiver(document_version_uploaded)
def handle_document_version_uploaded(
    sender,
    document,
    version,
    actor=None,
    **kwargs,
):
    """Placeholder for future notifications on version uploads."""
    return None


@receiver(document_approved)
def handle_document_approved(sender, document, actor=None, **kwargs):
    """Placeholder for future notifications on document approvals."""
    return None


@receiver(document_rejected)
def handle_document_rejected(sender, document, actor=None, **kwargs):
    """Placeholder for future notifications on document rejections."""
    return None


@receiver(document_downloaded)
def handle_document_downloaded(sender, document, actor=None, **kwargs):
    """Placeholder for future analytics or notifications on downloads."""
    return None
