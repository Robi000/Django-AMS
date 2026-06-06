from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Sum

from apps.finance.exceptions import FinanceBalanceError
from apps.finance.models import (
    MONEY_ZERO,
    AdjustmentStatus,
    BalanceMovement,
    BalanceMovementType,
    BankAccount,
    ExpenseStatus,
    ExpenseTransaction,
    FinanceAuditAction,
    IncomeStatus,
    IncomeTransaction,
    InterestAdjustment,
)
from apps.finance.signals import balance_changed

from .finance_audit_service import FinanceAuditService

MONEY_QUANT = Decimal("0.01")


class BalanceEngineService:
    """Concurrency-safe balance mutation engine."""

    @staticmethod
    def quantize(value) -> Decimal:
        """Quantize money values to two decimal places."""
        return Decimal(value).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)

    @classmethod
    def calculate_available_balance(cls, bank_account: BankAccount) -> Decimal:
        """Return the current available balance."""
        bank = BankAccount.objects.get(pk=bank_account.pk)
        return cls.quantize(bank.available_balance)

    @classmethod
    def validate_available_balance(
        cls,
        *,
        bank_account: BankAccount,
        requested_amount,
    ) -> None:
        """Raise when requested amount exceeds available balance."""
        amount = cls.quantize(requested_amount)
        available = cls.calculate_available_balance(bank_account)
        if amount > available:
            raise FinanceBalanceError("Expense exceeds available balance.")

    @classmethod
    def _save_bank_balance(cls, bank: BankAccount) -> None:
        bank.current_balance = cls.quantize(bank.current_balance)
        bank.available_balance = cls.quantize(bank.available_balance)
        bank._allow_balance_update = True
        try:
            bank.full_clean()
            bank.save(
                update_fields=[
                    "current_balance",
                    "available_balance",
                    "updated_at",
                ]
            )
        finally:
            bank._allow_balance_update = False

    @classmethod
    @transaction.atomic
    def apply_income_transaction(
        cls,
        *,
        income: IncomeTransaction,
        actor=None,
    ) -> BalanceMovement:
        """Increase balances for a finalized income transaction."""
        locked_income = IncomeTransaction.objects.select_for_update().get(
            pk=income.pk
        )
        bank = BankAccount.objects.select_for_update().get(
            pk=locked_income.bank_account_id
        )
        amount = cls.quantize(locked_income.amount)
        before = cls.quantize(bank.current_balance)
        bank.current_balance += amount
        bank.available_balance += amount
        cls._save_bank_balance(bank)

        movement = BalanceMovement.objects.create(
            bank_account=bank,
            movement_type=BalanceMovementType.INCOME,
            amount=amount,
            balance_before=before,
            balance_after=cls.quantize(bank.current_balance),
            income_transaction=locked_income,
            created_by=actor,
        )
        FinanceAuditService.log_event(
            action=FinanceAuditAction.BALANCE_CHANGED,
            actor=actor,
            bank_account=bank,
            income_transaction=locked_income,
            metadata={"movement_id": str(movement.id)},
        )
        balance_changed.send(
            sender=BankAccount,
            bank_account=bank,
            actor=actor,
        )
        return movement

    @classmethod
    @transaction.atomic
    def apply_expense_transaction(
        cls,
        *,
        expense: ExpenseTransaction,
        actor=None,
    ) -> BalanceMovement:
        """Deduct balances for an approved expense transaction."""
        locked_expense = ExpenseTransaction.objects.select_for_update().get(
            pk=expense.pk
        )
        bank = BankAccount.objects.select_for_update().get(
            pk=locked_expense.bank_from_id
        )
        amount = cls.quantize(locked_expense.amount)
        if amount > bank.available_balance:
            FinanceAuditService.log_finalization_blocked(
                actor=actor,
                expense_transaction=locked_expense,
                bank_account=bank,
                reason="Expense exceeds available balance.",
            )
            raise FinanceBalanceError("Expense exceeds available balance.")

        before = cls.quantize(bank.current_balance)
        bank.current_balance -= amount
        bank.available_balance -= amount
        cls._save_bank_balance(bank)

        movement = BalanceMovement.objects.create(
            bank_account=bank,
            movement_type=BalanceMovementType.EXPENSE,
            amount=amount,
            balance_before=before,
            balance_after=cls.quantize(bank.current_balance),
            expense_transaction=locked_expense,
            created_by=actor,
        )
        FinanceAuditService.log_event(
            action=FinanceAuditAction.BALANCE_CHANGED,
            actor=actor,
            bank_account=bank,
            expense_transaction=locked_expense,
            metadata={"movement_id": str(movement.id)},
        )
        balance_changed.send(
            sender=BankAccount,
            bank_account=bank,
            actor=actor,
        )
        return movement

    @classmethod
    @transaction.atomic
    def apply_interest_adjustment(
        cls,
        *,
        adjustment: InterestAdjustment,
        actor=None,
    ) -> BalanceMovement:
        """Apply positive or negative approved balance adjustments."""
        locked_adjustment = InterestAdjustment.objects.select_for_update().get(
            pk=adjustment.pk
        )
        bank = BankAccount.objects.select_for_update().get(
            pk=locked_adjustment.bank_account_id
        )
        amount = cls.quantize(locked_adjustment.amount)
        if bank.available_balance + amount < MONEY_ZERO:
            FinanceAuditService.log_finalization_blocked(
                actor=actor,
                interest_adjustment=locked_adjustment,
                bank_account=bank,
                reason="Adjustment would overdraw balance.",
            )
            raise FinanceBalanceError("Adjustment would overdraw balance.")

        before = cls.quantize(bank.current_balance)
        bank.current_balance += amount
        bank.available_balance += amount
        cls._save_bank_balance(bank)

        movement = BalanceMovement.objects.create(
            bank_account=bank,
            movement_type=BalanceMovementType.ADJUSTMENT,
            amount=amount,
            balance_before=before,
            balance_after=cls.quantize(bank.current_balance),
            interest_adjustment=locked_adjustment,
            created_by=actor,
        )
        FinanceAuditService.log_event(
            action=FinanceAuditAction.BALANCE_CHANGED,
            actor=actor,
            bank_account=bank,
            interest_adjustment=locked_adjustment,
            metadata={"movement_id": str(movement.id)},
        )
        balance_changed.send(
            sender=BankAccount,
            bank_account=bank,
            actor=actor,
        )
        return movement

    @classmethod
    def recomputed_balance(cls, bank_account: BankAccount) -> Decimal:
        """Calculate final balance from finalized domain records."""
        income_total = (
            IncomeTransaction.objects.filter(
                bank_account=bank_account,
                status=IncomeStatus.FINALIZED,
            ).aggregate(total=Sum("amount"))["total"]
            or MONEY_ZERO
        )
        expense_total = (
            ExpenseTransaction.objects.filter(
                bank_from=bank_account,
                status=ExpenseStatus.FINALIZED,
            ).aggregate(total=Sum("amount"))["total"]
            or MONEY_ZERO
        )
        adjustment_total = (
            InterestAdjustment.objects.filter(
                bank_account=bank_account,
                status=AdjustmentStatus.FINALIZED,
            ).aggregate(total=Sum("amount"))["total"]
            or MONEY_ZERO
        )
        return cls.quantize(
            bank_account.opening_balance
            + income_total
            - expense_total
            + adjustment_total
        )
