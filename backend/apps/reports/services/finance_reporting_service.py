from __future__ import annotations

from datetime import date
from decimal import Decimal

from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth

from apps.finance.models import (
    BalanceMovement,
    BalanceSnapshot,
    FinanceTransactionType,
)

from ..selectors.finance_selectors import FinanceSelectors

MONEY_ZERO = Decimal("0.00")


class FinanceReportingService:
    """Official finance analytics based on finalized records only."""

    @staticmethod
    def get_finance_totals(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        bank_account=None,
    ) -> dict:
        income = FinanceSelectors.finalized_income(
            start_date=start_date,
            end_date=end_date,
            bank_account=bank_account,
        )
        expenses = FinanceSelectors.finalized_expenses(
            start_date=start_date,
            end_date=end_date,
            bank_account=bank_account,
        )
        adjustments = FinanceSelectors.finalized_adjustments(
            start_date=start_date,
            end_date=end_date,
            bank_account=bank_account,
        )
        return {
            "total_income": _sum_amount(income),
            "total_expenses": _sum_amount(expenses),
            "total_adjustments": _sum_amount(adjustments),
            "income_count": income.count(),
            "expense_count": expenses.count(),
            "adjustment_count": adjustments.count(),
        }

    @staticmethod
    def get_category_breakdown(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        income = FinanceSelectors.finalized_income(
            start_date=start_date,
            end_date=end_date,
        )
        expenses = FinanceSelectors.finalized_expenses(
            start_date=start_date,
            end_date=end_date,
        )
        return {
            "income": list(
                income.values("category__name")
                .annotate(total=Sum("amount"), count=Count("id"))
                .order_by("category__name")
            ),
            "expenses": list(
                expenses.values("category__name")
                .annotate(total=Sum("amount"), count=Count("id"))
                .order_by("category__name")
            ),
        }

    @staticmethod
    def get_monthly_balance_movement(year: int | None = None) -> list[dict]:
        queryset = BalanceMovement.objects.select_related("bank_account")
        if year:
            queryset = queryset.filter(created_at__year=year)
        return list(
            queryset.annotate(month=TruncMonth("created_at"))
            .values("month", "movement_type")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("month", "movement_type")
        )

    @staticmethod
    def get_bank_account_summaries() -> list[dict]:
        return [
            {
                "id": str(bank.id),
                "bank_name": bank.bank_name,
                "account_name": bank.account_name,
                "currency": bank.currency,
                "current_balance": bank.current_balance,
                "available_balance": bank.available_balance,
            }
            for bank in FinanceSelectors.bank_accounts().order_by(
                "bank_name",
                "account_name",
            )
        ]

    @staticmethod
    def get_reconciliation_summaries(
        *,
        year: int | None = None,
        month: int | None = None,
    ) -> list[dict]:
        snapshots = BalanceSnapshot.objects.select_related("bank_account")
        if year:
            snapshots = snapshots.filter(period_year=year)
        if month:
            snapshots = snapshots.filter(period_month=month)
        return [
            {
                "bank_account": str(snapshot.bank_account),
                "period_year": snapshot.period_year,
                "period_month": snapshot.period_month,
                "opening_balance": snapshot.opening_balance,
                "closing_balance": snapshot.closing_balance,
                "total_income": snapshot.total_income,
                "total_expense": snapshot.total_expense,
                "total_adjustments": snapshot.total_adjustments,
                "is_reconciled": (
                    snapshot.opening_balance
                    + snapshot.total_income
                    - snapshot.total_expense
                    + snapshot.total_adjustments
                    == snapshot.closing_balance
                ),
            }
            for snapshot in snapshots.order_by(
                "-period_year",
                "-period_month",
            )
        ]

    @staticmethod
    def get_membership_payment_summary(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        income = FinanceSelectors.finalized_income(
            start_date=start_date,
            end_date=end_date,
        ).filter(category__transaction_type=FinanceTransactionType.INCOME)
        membership_income = income.filter(category__name__icontains="member")
        return {
            "total_membership_payments": _sum_amount(membership_income),
            "count": membership_income.count(),
        }

    @staticmethod
    def get_donation_summary(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        income = FinanceSelectors.finalized_income(
            start_date=start_date,
            end_date=end_date,
        ).filter(category__name__icontains="donation")
        return {
            "total_donations": _sum_amount(income),
            "count": income.count(),
        }

    @staticmethod
    def get_summary(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        return {
            "totals": FinanceReportingService.get_finance_totals(
                start_date=start_date,
                end_date=end_date,
            ),
            "category_breakdown": (
                FinanceReportingService.get_category_breakdown(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "bank_accounts": (
                FinanceReportingService.get_bank_account_summaries()
            ),
            "membership_payments": (
                FinanceReportingService.get_membership_payment_summary(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "donations": FinanceReportingService.get_donation_summary(
                start_date=start_date,
                end_date=end_date,
            ),
        }


def _sum_amount(queryset) -> Decimal:
    return queryset.aggregate(total=Sum("amount"))["total"] or MONEY_ZERO
