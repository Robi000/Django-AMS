from __future__ import annotations

from apps.finance.models import (
    ExpenseTransaction,
    IncomeTransaction,
    Receipt,
)

from .receipt_generation_service import ReceiptGenerationService


class ReceiptService:
    """Receipt generation service."""

    @staticmethod
    def _next_receipt_number() -> str:
        """Generate a unique monthly receipt number."""
        return ReceiptGenerationService.generate_receipt_number()

    @classmethod
    def generate_for_income(
        cls,
        *,
        income: IncomeTransaction,
        generated_by=None,
    ) -> Receipt:
        """Generate an immutable income receipt."""
        return ReceiptGenerationService.generate_income_receipt(
            income=income,
            generated_by=generated_by,
        )

    @classmethod
    def generate_for_expense(
        cls,
        *,
        expense: ExpenseTransaction,
        generated_by=None,
    ) -> Receipt:
        """Generate an immutable expense receipt."""
        return ReceiptGenerationService.generate_expense_receipt(
            expense=expense,
            generated_by=generated_by,
        )
