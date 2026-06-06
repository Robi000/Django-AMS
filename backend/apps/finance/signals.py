from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import Signal, receiver

from apps.approvals.models import ApprovalOutcome

income_finalized = Signal()
expense_submitted = Signal()
expense_approved = Signal()
expense_rejected = Signal()
expense_finalized = Signal()
balance_changed = Signal()
receipt_generated = Signal()


@receiver(post_save, sender=ApprovalOutcome)
def apply_finance_approval_outcome(
    sender,
    instance: ApprovalOutcome,
    created: bool,
    **kwargs,
) -> None:
    """Delegate approval outcomes to finance approval service."""
    if not created:
        return

    from apps.finance.services.finance_approval_service import (
        FinanceApprovalService,
    )

    FinanceApprovalService.handle_approval_resolution(instance)


@receiver(income_finalized)
@receiver(expense_submitted)
@receiver(expense_approved)
@receiver(expense_rejected)
@receiver(expense_finalized)
@receiver(balance_changed)
@receiver(receipt_generated)
def finance_event_placeholder(sender, **kwargs) -> None:
    """Placeholder for future notifications/tasks."""
    return None
