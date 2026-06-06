from __future__ import annotations

from datetime import date

from django.db.models import Sum
from django.db.models.functions import ExtractMonth

from apps.finance.models import (
    MONEY_ZERO,
    BalanceMovement,
    BankAccount,
    ExpenseStatus,
    ExpenseTransaction,
    FinanceTransactionType,
    IncomeStatus,
    IncomeTransaction,
    PaymentMethod,
)

from .balance_engine_service import BalanceEngineService
from .finance_summary_service import FinanceSummaryService


class FinanceReportingService:
    """Operational report calculators for finance dashboards and exports."""

    @classmethod
    def generate_monthly_report(
        cls,
        *,
        bank_account: BankAccount,
        start_date: date,
        end_date: date,
    ) -> dict[str, object]:
        """Return a full monthly finance report."""
        summary = FinanceSummaryService.get_monthly_financial_summary(
            bank_account=bank_account,
            start_date=start_date,
            end_date=end_date,
        )
        return {
            **summary,
            "income_by_category": FinanceSummaryService.get_category_breakdown(
                transaction_type=FinanceTransactionType.INCOME,
                start_date=start_date,
                end_date=end_date,
            ),
            "expense_by_category": (
                FinanceSummaryService.get_category_breakdown(
                    transaction_type=FinanceTransactionType.EXPENSE,
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "balance_movements": cls.generate_balance_movement_report(
                bank_account=bank_account,
                start_date=start_date,
                end_date=end_date,
            ),
        }

    @classmethod
    def generate_yearly_report(
        cls,
        *,
        bank_account: BankAccount,
        year: int,
    ) -> dict[str, object]:
        """Return month-by-month income and expense totals."""
        income = (
            IncomeTransaction.objects.filter(
                bank_account=bank_account,
                status=IncomeStatus.FINALIZED,
                payment_date__year=year,
            )
            .annotate(month=ExtractMonth("payment_date"))
            .values("month")
            .annotate(total=Sum("amount"))
            .order_by("month")
        )
        expenses = (
            ExpenseTransaction.objects.filter(
                bank_from=bank_account,
                status=ExpenseStatus.FINALIZED,
                finalized_at__year=year,
            )
            .annotate(month=ExtractMonth("finalized_at"))
            .values("month")
            .annotate(total=Sum("amount"))
            .order_by("month")
        )
        return {
            "bank_account_id": str(bank_account.id),
            "year": year,
            "income": [
                {
                    "month": row["month"],
                    "total": BalanceEngineService.quantize(
                        row["total"] or MONEY_ZERO
                    ),
                }
                for row in income
            ],
            "expenses": [
                {
                    "month": row["month"],
                    "total": BalanceEngineService.quantize(
                        row["total"] or MONEY_ZERO
                    ),
                }
                for row in expenses
            ],
        }

    @classmethod
    def generate_category_report(
        cls,
        *,
        transaction_type: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, object]:
        """Return category totals for income or expense."""
        return {
            "transaction_type": transaction_type,
            "results": FinanceSummaryService.get_category_breakdown(
                transaction_type=transaction_type,
                start_date=start_date,
                end_date=end_date,
            ),
        }

    @classmethod
    def generate_bank_account_summary(
        cls,
        *,
        bank_account: BankAccount,
    ) -> dict[str, object]:
        """Return current balance summary for one bank account."""
        return FinanceSummaryService.get_current_balance(
            bank_account=bank_account,
        )

    @classmethod
    def generate_balance_movement_report(
        cls,
        *,
        bank_account: BankAccount,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, object]]:
        """Return immutable balance movements within a period."""
        movements = BalanceMovement.objects.filter(
            bank_account=bank_account,
            created_at__date__range=(start_date, end_date),
        ).select_related("created_by")
        return [
            {
                "id": str(movement.id),
                "movement_type": movement.movement_type,
                "amount": movement.amount,
                "balance_before": movement.balance_before,
                "balance_after": movement.balance_after,
                "created_at": movement.created_at,
            }
            for movement in movements
        ]

    @classmethod
    def generate_membership_payment_summary(
        cls,
        *,
        start_date: date,
        end_date: date,
    ) -> dict[str, object]:
        """Return membership-payment income summary."""
        queryset = IncomeTransaction.objects.filter(
            status=IncomeStatus.FINALIZED,
            payment_date__range=(start_date, end_date),
            category__name__icontains="membership",
        )
        return {
            "count": queryset.count(),
            "total": BalanceEngineService.quantize(
                queryset.aggregate(total=Sum("amount"))["total"] or MONEY_ZERO
            ),
        }

    @classmethod
    def generate_donation_summary(
        cls,
        *,
        start_date: date,
        end_date: date,
    ) -> dict[str, object]:
        """Return donation income summary."""
        queryset = IncomeTransaction.objects.filter(
            status=IncomeStatus.FINALIZED,
            payment_date__range=(start_date, end_date),
            category__name__icontains="donation",
            payment_method=PaymentMethod.MANUAL_BANK_TRANSFER,
        )
        return {
            "count": queryset.count(),
            "total": BalanceEngineService.quantize(
                queryset.aggregate(total=Sum("amount"))["total"] or MONEY_ZERO
            ),
        }
