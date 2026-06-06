from __future__ import annotations

from datetime import date

from django.db.models import Q, QuerySet, Sum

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
from apps.finance.services.balance_service import BalanceService


def get_bank_balance(bank_account: BankAccount) -> dict[str, object]:
    """Return stored and recomputed balance values for reconciliation."""
    return {
        "bank_account_id": str(bank_account.id),
        "bank_name": bank_account.bank_name,
        "account_name": bank_account.account_name,
        "current_balance": BalanceService.quantize(
            bank_account.current_balance
        ),
        "available_balance": BalanceService.quantize(
            bank_account.available_balance
        ),
        "recomputed_balance": BalanceService.recomputed_balance(bank_account),
    }


def get_monthly_summary(
    *,
    bank_account: BankAccount | None = None,
    start_date: date,
    end_date: date,
) -> dict[str, object]:
    """Return finalized monthly finance totals."""
    income_queryset = IncomeTransaction.objects.filter(
        status=IncomeStatus.FINALIZED,
        payment_date__range=(start_date, end_date),
    )
    expense_queryset = ExpenseTransaction.objects.filter(
        status=ExpenseStatus.FINALIZED,
        finalized_at__date__range=(start_date, end_date),
    )
    adjustment_queryset = InterestAdjustment.objects.filter(
        status=AdjustmentStatus.FINALIZED,
        adjustment_date__range=(start_date, end_date),
    )
    if bank_account is not None:
        income_queryset = income_queryset.filter(bank_account=bank_account)
        expense_queryset = expense_queryset.filter(bank_from=bank_account)
        adjustment_queryset = adjustment_queryset.filter(
            bank_account=bank_account
        )

    total_income = income_queryset.aggregate(total=Sum("amount"))["total"]
    total_expense = expense_queryset.aggregate(total=Sum("amount"))["total"]
    total_adjustments = adjustment_queryset.aggregate(total=Sum("amount"))[
        "total"
    ]
    return {
        "bank_account_id": str(bank_account.id) if bank_account else "",
        "bank_name": bank_account.bank_name if bank_account else "",
        "account_name": bank_account.account_name if bank_account else "",
        "start_date": start_date,
        "end_date": end_date,
        "total_income": BalanceService.quantize(total_income or MONEY_ZERO),
        "total_expense": BalanceService.quantize(total_expense or MONEY_ZERO),
        "total_adjustments": BalanceService.quantize(
            total_adjustments or MONEY_ZERO
        ),
    }


def get_pending_expenses() -> QuerySet[ExpenseTransaction]:
    """Return expenses waiting for approval."""
    return (
        ExpenseTransaction.objects.select_related(
            "category",
            "bank_from",
        )
        .filter(status=ExpenseStatus.PENDING_APPROVAL)
        .order_by("-created_at")
    )


def get_income_by_category() -> QuerySet[FinanceCategory]:
    """Return income categories with finalized totals annotated."""
    return FinanceCategory.objects.filter(
        transaction_type=FinanceTransactionType.INCOME,
    ).annotate(
        finalized_total=Sum(
            "income_transactions__amount",
            filter=Q(income_transactions__status=IncomeStatus.FINALIZED),
        )
    )


def get_expense_by_category() -> QuerySet[FinanceCategory]:
    """Return expense categories with finalized totals annotated."""
    return FinanceCategory.objects.filter(
        transaction_type=FinanceTransactionType.EXPENSE,
    ).annotate(
        finalized_total=Sum(
            "expense_transactions__amount",
            filter=Q(expense_transactions__status=ExpenseStatus.FINALIZED),
        )
    )


def income_queryset() -> QuerySet[IncomeTransaction]:
    """Optimized income queryset for API/admin reads."""
    return IncomeTransaction.objects.select_related(
        "category",
        "bank_account",
        "related_member",
        "finalized_by",
        "receipt",
    )


def expense_queryset() -> QuerySet[ExpenseTransaction]:
    """Optimized expense queryset for API/admin reads."""
    return ExpenseTransaction.objects.select_related(
        "category",
        "bank_from",
        "finalized_by",
    ).prefetch_related("approval_records")
