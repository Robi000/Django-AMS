from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.finance.models import (
    AdjustmentStatus,
    ExpenseStatus,
    ExpenseTransaction,
    FinanceAuditAction,
    IncomeStatus,
    IncomeTransaction,
    InterestAdjustment,
)
from apps.finance.signals import (
    expense_approved,
    expense_finalized,
    income_finalized,
)

from .balance_engine_service import BalanceEngineService
from .finance_audit_service import FinanceAuditService
from .governance_validation_service import GovernanceValidationService
from .receipt_service import ReceiptService


class TransactionFinalizationService:
    """Only service authorized to finalize finance transactions."""

    @classmethod
    @transaction.atomic
    def finalize_income(
        cls,
        *,
        income: IncomeTransaction,
        actor=None,
    ) -> IncomeTransaction:
        """Finalize income, apply balance increase, and generate receipt."""
        locked_income = IncomeTransaction.objects.select_for_update().get(
            pk=income.pk
        )
        GovernanceValidationService.validate_income_finalizable(locked_income)
        BalanceEngineService.apply_income_transaction(
            income=locked_income,
            actor=actor,
        )
        locked_income.status = IncomeStatus.FINALIZED
        locked_income.finalized_at = timezone.now()
        locked_income.finalized_by = actor
        locked_income.save(
            update_fields=[
                "status",
                "finalized_at",
                "finalized_by",
                "updated_at",
            ]
        )
        receipt = ReceiptService.generate_for_income(
            income=locked_income,
            generated_by=actor,
        )
        FinanceAuditService.log_event(
            action=FinanceAuditAction.INCOME_FINALIZED,
            actor=actor,
            income_transaction=locked_income,
            receipt=receipt,
        )
        income_finalized.send(
            sender=IncomeTransaction,
            income=locked_income,
            actor=actor,
        )
        return locked_income

    @classmethod
    @transaction.atomic
    def finalize_expense(
        cls,
        *,
        expense: ExpenseTransaction,
        actor=None,
        generate_receipt: bool = True,
    ) -> ExpenseTransaction:
        """Finalize approved expense and deduct balance safely."""
        locked_expense = ExpenseTransaction.objects.select_for_update().get(
            pk=expense.pk
        )
        GovernanceValidationService.validate_expense_finalizable(
            locked_expense
        )
        BalanceEngineService.validate_available_balance(
            bank_account=locked_expense.bank_from,
            requested_amount=locked_expense.amount,
        )
        BalanceEngineService.apply_expense_transaction(
            expense=locked_expense,
            actor=actor,
        )
        locked_expense.status = ExpenseStatus.FINALIZED
        locked_expense.finalized_at = timezone.now()
        locked_expense.finalized_by = actor
        locked_expense.save(
            update_fields=[
                "status",
                "finalized_at",
                "finalized_by",
                "updated_at",
            ]
        )
        receipt = None
        if generate_receipt:
            receipt = ReceiptService.generate_for_expense(
                expense=locked_expense,
                generated_by=actor,
            )
        FinanceAuditService.log_event(
            action=FinanceAuditAction.TRANSACTION_FINALIZED,
            actor=actor,
            expense_transaction=locked_expense,
            receipt=receipt,
        )
        expense_approved.send(
            sender=ExpenseTransaction,
            expense=locked_expense,
            actor=actor,
        )
        expense_finalized.send(
            sender=ExpenseTransaction,
            expense=locked_expense,
            actor=actor,
        )
        return locked_expense

    @classmethod
    @transaction.atomic
    def finalize_interest_adjustment(
        cls,
        *,
        adjustment: InterestAdjustment,
        actor=None,
    ) -> InterestAdjustment:
        """Finalize approved interest/correction adjustment."""
        locked_adjustment = InterestAdjustment.objects.select_for_update().get(
            pk=adjustment.pk
        )
        GovernanceValidationService.validate_adjustment_finalizable(
            locked_adjustment
        )
        BalanceEngineService.apply_interest_adjustment(
            adjustment=locked_adjustment,
            actor=actor,
        )
        locked_adjustment.status = AdjustmentStatus.FINALIZED
        locked_adjustment.save(update_fields=["status", "updated_at"])
        FinanceAuditService.log_event(
            action=FinanceAuditAction.TRANSACTION_FINALIZED,
            actor=actor,
            interest_adjustment=locked_adjustment,
        )
        return locked_adjustment
