from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.core.choices import ApprovalStatus
from apps.finance.models import (
    ExpenseStatus,
    ExpenseTransaction,
    FinanceAuditAction,
)
from apps.finance.signals import expense_rejected, expense_submitted

from .balance_engine_service import BalanceEngineService
from .finance_audit_service import FinanceAuditService
from .governance_validation_service import GovernanceValidationService
from .transaction_finalization_service import TransactionFinalizationService


class ExpenseWorkflowService:
    """Orchestrates expense approval and finalization lifecycle."""

    @classmethod
    @transaction.atomic
    def submit_expense_request(
        cls,
        *,
        expense: ExpenseTransaction,
        actor=None,
    ):
        """Submit a draft expense without touching balances."""
        GovernanceValidationService.require_finance_manager(actor)
        locked_expense = ExpenseTransaction.objects.select_for_update().get(
            pk=expense.pk
        )
        pending = locked_expense.approval_records.filter(
            approval_request__status=ApprovalStatus.PENDING
        ).first()
        if pending is not None:
            return pending.approval_request

        GovernanceValidationService.validate_expense_submittable(
            locked_expense
        )
        BalanceEngineService.validate_available_balance(
            bank_account=locked_expense.bank_from,
            requested_amount=locked_expense.amount,
        )
        locked_expense.available_balance_at_request = (
            BalanceEngineService.calculate_available_balance(
                locked_expense.bank_from
            )
        )
        locked_expense.status = ExpenseStatus.PENDING_APPROVAL
        locked_expense.save(
            update_fields=[
                "available_balance_at_request",
                "status",
                "updated_at",
            ]
        )

        from .finance_approval_service import FinanceApprovalService

        approval_request = (
            FinanceApprovalService.create_finance_approval_request(
                target=locked_expense,
                requested_by=actor,
            )
        )
        FinanceAuditService.log_event(
            action=FinanceAuditAction.EXPENSE_SUBMITTED,
            actor=actor,
            expense_transaction=locked_expense,
            approval_request=approval_request,
            metadata={
                "available_balance_at_request": str(
                    locked_expense.available_balance_at_request
                )
            },
        )
        expense_submitted.send(
            sender=ExpenseTransaction,
            expense=locked_expense,
            actor=actor,
        )
        return approval_request

    @classmethod
    @transaction.atomic
    def approve_expense_workflow(
        cls,
        *,
        expense: ExpenseTransaction,
        approved_by=None,
    ) -> ExpenseTransaction:
        """Handle approved finance outcome and trigger finalization."""
        locked_expense = ExpenseTransaction.objects.select_for_update().get(
            pk=expense.pk
        )
        if locked_expense.status == ExpenseStatus.FINALIZED:
            return locked_expense
        locked_expense.status = ExpenseStatus.APPROVED
        locked_expense.save(update_fields=["status", "updated_at"])
        FinanceAuditService.log_event(
            action=FinanceAuditAction.APPROVAL_APPROVED,
            actor=approved_by,
            expense_transaction=locked_expense,
        )
        return TransactionFinalizationService.finalize_expense(
            expense=locked_expense,
            actor=approved_by,
        )

    @classmethod
    @transaction.atomic
    def reject_expense_workflow(
        cls,
        *,
        expense: ExpenseTransaction,
        rejected_by=None,
        reason: str = "",
    ) -> ExpenseTransaction:
        """Reject an expense without changing any bank balance."""
        locked_expense = ExpenseTransaction.objects.select_for_update().get(
            pk=expense.pk
        )
        if locked_expense.status == ExpenseStatus.FINALIZED:
            return locked_expense
        locked_expense.status = ExpenseStatus.REJECTED
        locked_expense.save(update_fields=["status", "updated_at"])
        FinanceAuditService.log_event(
            action=FinanceAuditAction.APPROVAL_REJECTED,
            actor=rejected_by,
            expense_transaction=locked_expense,
            metadata={
                "reason": reason,
                "rejected_at": timezone.now().isoformat(),
            },
        )
        expense_rejected.send(
            sender=ExpenseTransaction,
            expense=locked_expense,
            actor=rejected_by,
        )
        return locked_expense
