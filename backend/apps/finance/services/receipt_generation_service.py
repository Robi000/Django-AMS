from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.finance.models import (
    ExpenseStatus,
    ExpenseTransaction,
    FinanceAuditAction,
    IncomeStatus,
    IncomeTransaction,
    Receipt,
    ReceiptTransactionType,
)
from apps.finance.signals import receipt_generated

from .finance_audit_service import FinanceAuditService


class ReceiptGenerationService:
    """Concurrency-safe immutable receipt generation service."""

    @staticmethod
    def generate_receipt_number() -> str:
        """Generate RCP-{YEAR}-{MONTH}-{SEQUENCE} receipt numbers."""
        today = timezone.localdate()
        prefix = f"RCP-{today.year}-{today.month:02d}-"
        last_number = (
            Receipt.objects.select_for_update()
            .filter(receipt_number__startswith=prefix)
            .order_by("-receipt_number")
            .values_list("receipt_number", flat=True)
            .first()
        )
        sequence = int(last_number.rsplit("-", 1)[1]) + 1 if last_number else 1
        while True:
            receipt_number = f"{prefix}{sequence:04d}"
            if not Receipt.objects.filter(
                receipt_number=receipt_number
            ).exists():
                return receipt_number
            sequence += 1

    @staticmethod
    def build_receipt_metadata(*, transaction, transaction_type: str) -> dict:
        """Return spreadsheet/PDF-ready receipt metadata."""
        return {
            "transaction_type": transaction_type,
            "transaction_code": getattr(transaction, "transaction_code", ""),
            "amount": str(getattr(transaction, "amount", "")),
            "generated_at": timezone.now().isoformat(),
        }

    @staticmethod
    def generate_receipt_file_placeholder(receipt: Receipt) -> None:
        """Placeholder for future PDF generation without side effects."""
        return None

    @classmethod
    @transaction.atomic
    def generate_income_receipt(
        cls,
        *,
        income: IncomeTransaction,
        generated_by=None,
    ) -> Receipt:
        """Generate and attach an immutable income receipt."""
        locked_income = IncomeTransaction.objects.select_for_update().get(
            pk=income.pk
        )
        if locked_income.status != IncomeStatus.FINALIZED:
            raise ValidationError("Receipts require finalized income.")
        existing = getattr(locked_income, "generated_receipt", None)
        if existing is not None:
            return existing

        metadata = cls.build_receipt_metadata(
            transaction=locked_income,
            transaction_type=ReceiptTransactionType.INCOME,
        )
        receipt = Receipt.objects.create(
            receipt_number=cls.generate_receipt_number(),
            transaction_type=ReceiptTransactionType.INCOME,
            income_transaction=locked_income,
            generated_by=generated_by,
        )
        IncomeTransaction.objects.filter(pk=locked_income.pk).update(
            receipt=receipt
        )
        locked_income.receipt = receipt
        income.receipt = receipt
        cls.generate_receipt_file_placeholder(receipt)
        receipt_generated.send(
            sender=Receipt,
            receipt=receipt,
            actor=generated_by,
        )
        FinanceAuditService.log_event(
            action=FinanceAuditAction.RECEIPT_GENERATED,
            actor=generated_by,
            income_transaction=locked_income,
            receipt=receipt,
            metadata=metadata,
        )
        return receipt

    @classmethod
    @transaction.atomic
    def generate_expense_receipt(
        cls,
        *,
        expense: ExpenseTransaction,
        generated_by=None,
    ) -> Receipt:
        """Generate and attach an immutable expense receipt/voucher."""
        locked_expense = ExpenseTransaction.objects.select_for_update().get(
            pk=expense.pk
        )
        if locked_expense.status != ExpenseStatus.FINALIZED:
            raise ValidationError("Receipts require finalized expenses.")
        existing = getattr(locked_expense, "generated_receipt", None)
        if existing is not None:
            return existing

        metadata = cls.build_receipt_metadata(
            transaction=locked_expense,
            transaction_type=ReceiptTransactionType.EXPENSE,
        )
        receipt = Receipt.objects.create(
            receipt_number=cls.generate_receipt_number(),
            transaction_type=ReceiptTransactionType.EXPENSE,
            expense_transaction=locked_expense,
            generated_by=generated_by,
        )
        cls.generate_receipt_file_placeholder(receipt)
        receipt_generated.send(
            sender=Receipt,
            receipt=receipt,
            actor=generated_by,
        )
        FinanceAuditService.log_event(
            action=FinanceAuditAction.RECEIPT_GENERATED,
            actor=generated_by,
            expense_transaction=locked_expense,
            receipt=receipt,
            metadata=metadata,
        )
        return receipt
