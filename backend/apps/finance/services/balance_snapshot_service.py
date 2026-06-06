from __future__ import annotations

from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from apps.finance.models import BalanceSnapshot, BankAccount

from .balance_engine_service import BalanceEngineService


class BalanceSnapshotService:
    """Creates immutable official balance snapshots."""

    @staticmethod
    def snapshot_date_for(*, year: int, month: int) -> date:
        """Return canonical first-day snapshot date for a period."""
        return date(year, month, 1)

    @classmethod
    def previous_closing_balance(
        cls,
        *,
        bank_account: BankAccount,
        snapshot_date: date,
    ):
        """Return previous official closing or opening balance fallback."""
        previous = (
            BalanceSnapshot.objects.filter(
                bank_account=bank_account,
                snapshot_date__lt=snapshot_date,
            )
            .order_by("-snapshot_date")
            .first()
        )
        if previous is not None:
            return previous.closing_balance
        return bank_account.opening_balance

    @classmethod
    @transaction.atomic
    def create_snapshot(
        cls,
        *,
        bank_account: BankAccount,
        snapshot_date: date,
        total_income,
        total_expense,
        total_adjustments,
        generated_by_system: bool = False,
    ) -> BalanceSnapshot:
        """Create a non-recalculating immutable monthly snapshot."""
        BankAccount.objects.select_for_update().get(pk=bank_account.pk)
        if BalanceSnapshot.objects.filter(
            bank_account=bank_account,
            snapshot_date=snapshot_date,
        ).exists():
            raise ValidationError("This month is already closed.")

        opening_balance = BalanceEngineService.quantize(
            cls.previous_closing_balance(
                bank_account=bank_account,
                snapshot_date=snapshot_date,
            )
        )
        income_total = BalanceEngineService.quantize(total_income)
        expense_total = BalanceEngineService.quantize(total_expense)
        adjustment_total = BalanceEngineService.quantize(total_adjustments)
        closing_balance = BalanceEngineService.quantize(
            opening_balance + income_total - expense_total + adjustment_total
        )
        try:
            return BalanceSnapshot.objects.create(
                bank_account=bank_account,
                snapshot_date=snapshot_date,
                opening_balance=opening_balance,
                closing_balance=closing_balance,
                total_income=income_total,
                total_expense=expense_total,
                total_adjustments=adjustment_total,
                generated_by_system=generated_by_system,
            )
        except IntegrityError as exc:
            raise ValidationError("This month is already closed.") from exc
