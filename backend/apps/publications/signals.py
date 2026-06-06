from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import Signal, receiver

from apps.approvals.models import ApprovalOutcome, ApprovalRule
from apps.core.choices import ApprovalStatus

publication_submitted = Signal()
publication_approved = Signal()
publication_rejected = Signal()
publication_revision_requested = Signal()
publication_archived = Signal()


@receiver(post_save, sender=ApprovalOutcome)
def apply_publication_approval_outcome(
    sender,
    instance: ApprovalOutcome,
    created: bool,
    **kwargs,
) -> None:
    """Publish or reject publications when governance outcome is final."""
    if not created:
        return

    approval_request = instance.approval_request
    if (
        approval_request.action_type
        != ApprovalRule.ActionType.PUBLICATION_REVIEW
    ):
        return

    publication = approval_request.content_object
    if (
        publication is None
        or publication._meta.label != "publications.Publication"
    ):
        return

    from . import services

    if instance.final_status == ApprovalStatus.APPROVED:
        services.publish_publication(
            publication=publication,
            approved_by=instance.resolved_by,
            approval_request=approval_request,
            reason=instance.outcome_reason,
        )
    elif instance.final_status == ApprovalStatus.REJECTED:
        services.reject_publication(
            publication=publication,
            rejected_by=instance.resolved_by,
            approval_request=approval_request,
            reason=instance.outcome_reason,
        )


@receiver(publication_submitted)
@receiver(publication_approved)
@receiver(publication_rejected)
@receiver(publication_revision_requested)
@receiver(publication_archived)
def publication_event_placeholder(sender, **kwargs) -> None:
    """Placeholder hook for future notifications and async audit tasks."""
    return None
