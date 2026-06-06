from __future__ import annotations

from datetime import date

from django.db.models import Q, Sum

from apps.finance.models import (
    MONEY_ZERO,
    AdjustmentStatus,
    BankAccount,
    ExpenseStatus,
    ExpenseTransaction,
    FinanceCategory,
    FinanceTransactionType,
    IncomeStatus,
    IncomeTransaction,
    InterestAdjustment,
)

from .balance_engine_service import BalanceEngineService


class FinanceSummaryService:
    """Reusable optimized financial calculations for reports and dashboards."""

    @classmethod
    def get_total_income(
        cls,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        bank_account: BankAccount | None = None,
    ):
        """Return finalized income total for an optional period/bank."""
        queryset = IncomeTransaction.objects.filter(
            status=IncomeStatus.FINALIZED,
        )
        if start_date and end_date:
            queryset = queryset.filter(
                payment_date__range=(start_date, end_date)
            )
        if bank_account is not None:
            queryset = queryset.filter(bank_account=bank_account)
        return BalanceEngineService.quantize(
            queryset.aggregate(total=Sum("amount"))["total"] or MONEY_ZERO
        )

    @classmethod
    def get_total_expenses(
        cls,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        bank_account: BankAccount | None = None,
    ):
        """Return finalized expense total for an optional period/bank."""
        queryset = ExpenseTransaction.objects.filter(
            status=ExpenseStatus.FINALIZED,
        )
        if start_date and end_date:
            queryset = queryset.filter(
                finalized_at__date__range=(start_date, end_date)
            )
        if bank_account is not None:
            queryset = queryset.filter(bank_from=bank_account)
        return BalanceEngineService.quantize(
            queryset.aggregate(total=Sum("amount"))["total"] or MONEY_ZERO
        )

    @classmethod
    def get_total_adjustments(
        cls,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        bank_account: BankAccount | None = None,
    ):
        """Return finalized adjustment total for an optional period/bank."""
        queryset = InterestAdjustment.objects.filter(
            status=AdjustmentStatus.FINALIZED,
        )
        if start_date and end_date:
            queryset = queryset.filter(
                adjustment_date__range=(start_date, end_date)
            )
        if bank_account is not None:
            queryset = queryset.filter(bank_account=bank_account)
        return BalanceEngineService.quantize(
            queryset.aggregate(total=Sum("amount"))["total"] or MONEY_ZERO
        )

    @classmethod
    def get_current_balance(cls, *, bank_account: BankAccount):
        """Return current and available balances for one bank account."""
        bank = BankAccount.objects.get(pk=bank_account.pk)
        return {
            "bank_account_id": str(bank.id),
            "bank_name": bank.bank_name,
            "account_name": bank.account_name,
            "current_balance": BalanceEngineService.quantize(
                bank.current_balance
            ),
            "available_balance": BalanceEngineService.quantize(
                bank.available_balance
            ),
        }

    @classmethod
    def get_monthly_financial_summary(
        cls,
        *,
        bank_account: BankAccount,
        start_date: date,
        end_date: date,
    ) -> dict[str, object]:
        """Return income, expense, adjustment, and closing values."""
        total_income = cls.get_total_income(
            bank_account=bank_account,
            start_date=start_date,
            end_date=end_date,
        )
        total_expenses = cls.get_total_expenses(
            bank_account=bank_account,
            start_date=start_date,
            end_date=end_date,
        )
        total_adjustments = cls.get_total_adjustments(
            bank_account=bank_account,
            start_date=start_date,
            end_date=end_date,
        )
        closing_balance = BalanceEngineService.quantize(
            bank_account.current_balance
        )
        opening_balance = BalanceEngineService.quantize(
            closing_balance - total_income + total_expenses - total_adjustments
        )
        return {
            "bank_account_id": str(bank_account.id),
            "start_date": start_date,
            "end_date": end_date,
            "opening_balance": opening_balance,
            "total_income": total_income,
            "total_expenses": total_expenses,
            "total_adjustments": total_adjustments,
            "closing_balance": closing_balance,
        }

    @classmethod
    def get_category_breakdown(
        cls,
        *,
        transaction_type: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict[str, object]]:
        """Return totals grouped by finance category."""
        if transaction_type == FinanceTransactionType.INCOME:
            relation = "income_transactions"
            status_filter = {
                f"{relation}__status": IncomeStatus.FINALIZED,
            }
            date_filter = (
                {f"{relation}__payment_date__range": (start_date, end_date)}
                if start_date and end_date
                else {}
            )
        else:
            relation = "expense_transactions"
            status_filter = {
                f"{relation}__status": ExpenseStatus.FINALIZED,
            }
            date_filter = (
                {
                    f"{relation}__finalized_at__date__range": (
                        start_date,
                        end_date,
                    )
                }
                if start_date and end_date
                else {}
            )

        queryset = FinanceCategory.objects.filter(
            transaction_type=transaction_type,
        ).annotate(
            total=Sum(
                f"{relation}__amount",
                filter=Q(**status_filter, **date_filter),
            )
        )
        return [
            {
                "category_id": str(category.id),
                "category": category.name,
                "total": BalanceEngineService.quantize(
                    category.total or MONEY_ZERO
                ),
            }
            for category in queryset
        ]
