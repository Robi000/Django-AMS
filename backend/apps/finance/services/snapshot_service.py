from __future__ import annotations

from calendar import monthrange
from datetime import date

from django.db.models import Sum

from apps.finance.models import (
    MONEY_ZERO,
    AdjustmentStatus,
    BalanceSnapshot,
    BankAccount,
    ExpenseStatus,
    ExpenseTransaction,
    IncomeStatus,
    IncomeTransaction,
    InterestAdjustment,
)

from .balance_service import BalanceService
from .balance_snapshot_service import BalanceSnapshotService


class SnapshotService:
    """Monthly balance snapshot service."""

    @staticmethod
    def _month_bounds(value: date) -> tuple[date, date]:
        start = value.replace(day=1)
        end = value.replace(day=monthrange(value.year, value.month)[1])
        return start, end

    @classmethod
    def generate_monthly_snapshot(
        cls,
        *,
        bank_account: BankAccount,
        snapshot_date: date,
    ) -> BalanceSnapshot:
        """Create immutable monthly balance checkpoint."""
        start, end = cls._month_bounds(snapshot_date)
        income_total = (
            IncomeTransaction.objects.filter(
                bank_account=bank_account,
                status=IncomeStatus.FINALIZED,
                payment_date__range=(start, end),
            ).aggregate(total=Sum("amount"))["total"]
            or MONEY_ZERO
        )
        expense_total = (
            ExpenseTransaction.objects.filter(
                bank_from=bank_account,
                status=ExpenseStatus.FINALIZED,
                finalized_at__date__range=(start, end),
            ).aggregate(total=Sum("amount"))["total"]
            or MONEY_ZERO
        )
        adjustment_total = (
            InterestAdjustment.objects.filter(
                bank_account=bank_account,
                status=AdjustmentStatus.FINALIZED,
                adjustment_date__range=(start, end),
            ).aggregate(total=Sum("amount"))["total"]
            or MONEY_ZERO
        )
        return BalanceSnapshotService.create_snapshot(
            bank_account=bank_account,
            snapshot_date=start,
            total_income=BalanceService.quantize(income_total),
            total_expense=BalanceService.quantize(expense_total),
            total_adjustments=BalanceService.quantize(adjustment_total),
            generated_by_system=True,
        )
