from __future__ import annotations

from datetime import date

from apps.finance.models import (
    AdjustmentStatus,
    BankAccount,
    ExpenseStatus,
    ExpenseTransaction,
    IncomeStatus,
    IncomeTransaction,
    InterestAdjustment,
)


class FinanceSelectors:
    """Read-optimized finance query builders."""

    @staticmethod
    def bank_accounts():
        return BankAccount.objects.filter(is_active=True)

    @staticmethod
    def finalized_income(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        bank_account=None,
    ):
        queryset = IncomeTransaction.objects.select_related(
            "category",
            "bank_account",
            "related_member",
        ).filter(status=IncomeStatus.FINALIZED)
        if start_date:
            queryset = queryset.filter(finalized_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(finalized_at__date__lte=end_date)
        if bank_account:
            queryset = queryset.filter(bank_account=bank_account)
        return queryset

    @staticmethod
    def finalized_expenses(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        bank_account=None,
    ):
        queryset = ExpenseTransaction.objects.select_related(
            "category",
            "bank_from",
        ).filter(status=ExpenseStatus.FINALIZED)
        if start_date:
            queryset = queryset.filter(finalized_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(finalized_at__date__lte=end_date)
        if bank_account:
            queryset = queryset.filter(bank_from=bank_account)
        return queryset

    @staticmethod
    def finalized_adjustments(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        bank_account=None,
    ):
        queryset = InterestAdjustment.objects.select_related(
            "bank_account",
        ).filter(status=AdjustmentStatus.FINALIZED)
        if start_date:
            queryset = queryset.filter(adjustment_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(adjustment_date__lte=end_date)
        if bank_account:
            queryset = queryset.filter(bank_account=bank_account)
        return queryset
