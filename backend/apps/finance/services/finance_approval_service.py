from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.approvals.models import ApprovalOutcome, ApprovalRule
from apps.approvals.services import create_approval_request
from apps.core.choices import ApprovalStatus
from apps.finance.models import (
    AdjustmentStatus,
    ExpenseStatus,
    ExpenseTransaction,
    FinanceApprovalRecord,
    FinanceAuditAction,
    InterestAdjustment,
)

from .finance_audit_service import FinanceAuditService
from .governance_validation_service import GovernanceValidationService
from .transaction_finalization_service import TransactionFinalizationService


class FinanceApprovalService:
    """Finance-specific orchestration over the generic approval engine."""

    @classmethod
    @transaction.atomic
    def create_finance_approval_request(
        cls,
        *,
        target,
        requested_by=None,
    ):
        """Create ApprovalRequest and FinanceApprovalRecord for finance."""
        GovernanceValidationService.require_finance_manager(requested_by)
        GovernanceValidationService.validate_finance_approvers()
        approval_request = create_approval_request(
            target=target,
            requested_by=requested_by,
            action_type=ApprovalRule.ActionType.FINANCE_TRANSACTION,
        )
        if isinstance(target, ExpenseTransaction):
            FinanceApprovalRecord.objects.create(
                expense_transaction=target,
                approval_request=approval_request,
                final_status=ExpenseStatus.PENDING_APPROVAL,
            )
        elif isinstance(target, InterestAdjustment):
            FinanceApprovalRecord.objects.create(
                interest_adjustment=target,
                approval_request=approval_request,
                final_status=ExpenseStatus.PENDING_APPROVAL,
            )
        else:
            raise ValidationError("Unsupported finance approval target.")
        return approval_request

    @classmethod
    def validate_finance_approvers(cls) -> None:
        """Validate active required approver positions."""
        GovernanceValidationService.validate_finance_approvers()

    @classmethod
    @transaction.atomic
    def submit_expense(
        cls,
        *,
        expense: ExpenseTransaction,
        requested_by=None,
    ):
        """Backward-compatible expense submission entry point."""
        from .expense_workflow_service import ExpenseWorkflowService

        return ExpenseWorkflowService.submit_expense_request(
            expense=expense,
            actor=requested_by,
        )

    @classmethod
    @transaction.atomic
    def submit_interest_adjustment(
        cls,
        *,
        adjustment: InterestAdjustment,
        requested_by=None,
    ):
        """Submit interest/correction adjustment for finance approval."""
        GovernanceValidationService.require_finance_manager(requested_by)
        GovernanceValidationService.validate_finance_approvers()
        pending = adjustment.approval_records.filter(
            approval_request__status=ApprovalStatus.PENDING
        ).first()
        if pending is not None:
            return pending.approval_request

        approval_request = cls.create_finance_approval_request(
            target=adjustment,
            requested_by=requested_by,
        )
        return approval_request

    @classmethod
    @transaction.atomic
    def handle_approval_resolution(cls, outcome: ApprovalOutcome) -> None:
        """Resolve finance transaction after generic approval outcome."""
        request = outcome.approval_request
        if request.action_type != ApprovalRule.ActionType.FINANCE_TRANSACTION:
            return

        record = FinanceApprovalRecord.objects.filter(
            approval_request=request
        ).first()
        if record is None:
            return

        if record.expense_transaction_id:
            cls._handle_expense_resolution(record, outcome)
        elif record.interest_adjustment_id:
            cls._handle_adjustment_resolution(record, outcome)

    @classmethod
    def _handle_expense_resolution(
        cls,
        record: FinanceApprovalRecord,
        outcome: ApprovalOutcome,
    ) -> None:
        from .expense_workflow_service import ExpenseWorkflowService

        if outcome.final_status == ApprovalStatus.APPROVED:
            ExpenseWorkflowService.approve_expense_workflow(
                expense=record.expense_transaction,
                approved_by=outcome.resolved_by,
            )
            record.final_status = ExpenseStatus.FINALIZED
        elif outcome.final_status == ApprovalStatus.REJECTED:
            ExpenseWorkflowService.reject_expense_workflow(
                expense=record.expense_transaction,
                rejected_by=outcome.resolved_by,
                reason=outcome.outcome_reason,
            )
            record.final_status = ExpenseStatus.REJECTED
        else:
            return

        record.resolved_at = timezone.now()
        record.save(update_fields=["final_status", "resolved_at"])

    @classmethod
    def _handle_adjustment_resolution(
        cls,
        record: FinanceApprovalRecord,
        outcome: ApprovalOutcome,
    ) -> None:
        adjustment = record.interest_adjustment
        if outcome.final_status == ApprovalStatus.APPROVED:
            adjustment.status = AdjustmentStatus.APPROVED
            adjustment.save(update_fields=["status", "updated_at"])
            TransactionFinalizationService.finalize_interest_adjustment(
                adjustment=adjustment,
                actor=outcome.resolved_by,
            )
            record.final_status = ExpenseStatus.FINALIZED
            FinanceAuditService.log_event(
                action=FinanceAuditAction.APPROVAL_APPROVED,
                actor=outcome.resolved_by,
                interest_adjustment=adjustment,
                approval_request=outcome.approval_request,
            )
        elif outcome.final_status == ApprovalStatus.REJECTED:
            adjustment.status = AdjustmentStatus.REJECTED
            adjustment.save(update_fields=["status", "updated_at"])
            record.final_status = ExpenseStatus.REJECTED
            FinanceAuditService.log_event(
                action=FinanceAuditAction.APPROVAL_REJECTED,
                actor=outcome.resolved_by,
                interest_adjustment=adjustment,
                approval_request=outcome.approval_request,
            )
        else:
            return
        record.resolved_at = timezone.now()
        record.save(update_fields=["final_status", "resolved_at"])
