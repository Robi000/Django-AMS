from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.finance.models import (
    ExpenseStatus,
    ExpenseTransaction,
    FinanceCategory,
)

from .balance_engine_service import BalanceEngineService
from .expense_workflow_service import ExpenseWorkflowService
from .governance_validation_service import GovernanceValidationService
from .transaction_finalization_service import TransactionFinalizationService


class ExpenseService:
    """Expense transaction lifecycle service."""

    @staticmethod
    def _require_finance(user) -> None:
        GovernanceValidationService.require_finance_manager(user)

    @staticmethod
    def _next_expense_code() -> str:
        year = timezone.localdate().year
        prefix = f"EXP-{year}-"
        last_code = (
            ExpenseTransaction.objects.select_for_update()
            .filter(transaction_code__startswith=prefix)
            .order_by("-transaction_code")
            .values_list("transaction_code", flat=True)
            .first()
        )
        sequence = int(last_code.rsplit("-", 1)[1]) + 1 if last_code else 1
        while True:
            code = f"{prefix}{sequence:04d}"
            if not ExpenseTransaction.objects.filter(
                transaction_code=code
            ).exists():
                return code
            sequence += 1

    @classmethod
    @transaction.atomic
    def create_expense(
        cls,
        *,
        actor,
        receiver_name: str,
        amount,
        category: FinanceCategory,
        bank_from,
        reason: str,
        receiver_bank_details: str = "",
        contract_number: str = "",
        approval_document_number: str = "",
        submit_for_approval: bool = True,
    ) -> ExpenseTransaction:
        """Create an expense and optionally submit for approval."""
        cls._require_finance(actor)
        available = BalanceEngineService.calculate_available_balance(bank_from)
        amount = BalanceEngineService.quantize(amount)
        if amount > available:
            raise ValidationError("Expense exceeds available balance.")

        expense = ExpenseTransaction.objects.create(
            transaction_code=cls._next_expense_code(),
            receiver_name=receiver_name,
            amount=amount,
            category=category,
            bank_from=bank_from,
            receiver_bank_details=receiver_bank_details,
            contract_number=contract_number,
            approval_document_number=approval_document_number,
            reason=reason,
            available_balance_at_request=available,
            status=ExpenseStatus.DRAFT,
        )
        expense.full_clean()
        if submit_for_approval:
            ExpenseWorkflowService.submit_expense_request(
                expense=expense,
                actor=actor,
            )
            expense.refresh_from_db()
        return expense

    @classmethod
    def finalize_expense(
        cls,
        *,
        expense: ExpenseTransaction,
        actor,
    ) -> ExpenseTransaction:
        """Finalize an approved expense through finalization service."""
        cls._require_finance(actor)
        return TransactionFinalizationService.finalize_expense(
            expense=expense,
            actor=actor,
        )
