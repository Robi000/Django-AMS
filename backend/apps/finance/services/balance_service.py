from __future__ import annotations

from decimal import Decimal

from apps.finance.models import (
    BankAccount,
    ExpenseTransaction,
    IncomeTransaction,
    InterestAdjustment,
)

from .balance_engine_service import BalanceEngineService
from .transaction_finalization_service import TransactionFinalizationService


class BalanceService:
    """Backward-compatible facade over BalanceEngineService."""

    @staticmethod
    def quantize(value: Decimal) -> Decimal:
        """Quantize money values to two decimal places."""
        return BalanceEngineService.quantize(value)

    @classmethod
    def calculate_available_balance(cls, bank_account: BankAccount) -> Decimal:
        """Return the service-managed available balance."""
        return BalanceEngineService.calculate_available_balance(bank_account)

    @classmethod
    def validate_available_balance(
        cls,
        *,
        bank_account: BankAccount,
        requested_amount,
    ) -> None:
        """Validate requested amount against available balance."""
        BalanceEngineService.validate_available_balance(
            bank_account=bank_account,
            requested_amount=requested_amount,
        )

    @classmethod
    def apply_income(
        cls,
        *,
        income: IncomeTransaction,
        finalized_by=None,
    ) -> IncomeTransaction:
        """Finalize income through TransactionFinalizationService."""
        return TransactionFinalizationService.finalize_income(
            income=income,
            actor=finalized_by,
        )

    @classmethod
    def apply_expense(
        cls,
        *,
        expense: ExpenseTransaction,
        finalized_by=None,
    ) -> ExpenseTransaction:
        """Finalize approved expense through TransactionFinalizationService."""
        return TransactionFinalizationService.finalize_expense(
            expense=expense,
            actor=finalized_by,
        )

    @classmethod
    def apply_interest_adjustment(
        cls,
        *,
        adjustment: InterestAdjustment,
        finalized_by=None,
    ) -> InterestAdjustment:
        """Finalize approved adjustment through the finalization service."""
        return TransactionFinalizationService.finalize_interest_adjustment(
            adjustment=adjustment,
            actor=finalized_by,
        )

    @classmethod
    def recomputed_balance(cls, bank_account: BankAccount) -> Decimal:
        """Calculate final balance from finalized domain records."""
        return BalanceEngineService.recomputed_balance(bank_account)
