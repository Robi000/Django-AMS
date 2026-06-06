from __future__ import annotations

import calendar
from dataclasses import dataclass

from apps.finance.models import BalanceSnapshot

from .balance_engine_service import BalanceEngineService
from .finance_summary_service import FinanceSummaryService


@dataclass(frozen=True)
class ReconciliationResult:
    """Structured reconciliation response."""

    is_reconciled: bool
    expected_closing_balance: str
    actual_closing_balance: str
    discrepancies: list[str]

    def as_dict(self) -> dict[str, object]:
        """Return JSON-serializable result."""
        return {
            "is_reconciled": self.is_reconciled,
            "expected_closing_balance": self.expected_closing_balance,
            "actual_closing_balance": self.actual_closing_balance,
            "discrepancies": self.discrepancies,
        }


class ReconciliationService:
    """Verifies balance consistency for official snapshots."""

    @classmethod
    def reconcile_month(
        cls,
        *,
        snapshot: BalanceSnapshot,
    ) -> ReconciliationResult:
        """Verify opening + income - expenses + adjustments equals closing."""
        expected = BalanceEngineService.quantize(
            snapshot.opening_balance
            + snapshot.total_income
            - snapshot.total_expense
            + snapshot.total_adjustments
        )
        actual = BalanceEngineService.quantize(snapshot.closing_balance)
        discrepancies = []
        if expected != actual:
            discrepancies.append(
                "Snapshot formula mismatch: opening + income - expenses "
                "+ adjustments does not equal closing."
            )
        discrepancies.extend(
            cls.detect_balance_discrepancies(snapshot=snapshot)
        )
        return ReconciliationResult(
            is_reconciled=not discrepancies,
            expected_closing_balance=str(expected),
            actual_closing_balance=str(actual),
            discrepancies=discrepancies,
        )

    @classmethod
    def detect_balance_discrepancies(
        cls,
        *,
        snapshot: BalanceSnapshot,
    ) -> list[str]:
        """Detect stored snapshot totals that no longer match transactions."""
        start_date = snapshot.snapshot_date
        end_date = start_date.replace(
            day=calendar.monthrange(start_date.year, start_date.month)[1]
        )
        summary = FinanceSummaryService.get_monthly_financial_summary(
            bank_account=snapshot.bank_account,
            start_date=start_date,
            end_date=end_date,
        )
        discrepancies = []
        if summary["total_income"] != snapshot.total_income:
            discrepancies.append(
                "Stored income total differs from transactions."
            )
        if summary["total_expenses"] != snapshot.total_expense:
            discrepancies.append(
                "Stored expense total differs from transactions."
            )
        if summary["total_adjustments"] != snapshot.total_adjustments:
            discrepancies.append(
                "Stored adjustment total differs from transactions."
            )
        return discrepancies

    @classmethod
    def generate_reconciliation_report(
        cls,
        *,
        snapshot: BalanceSnapshot,
    ) -> dict[str, object]:
        """Return a reconciliation report for API/export use."""
        result = cls.reconcile_month(snapshot=snapshot)
        return {
            "snapshot_id": str(snapshot.id),
            "bank_account_id": str(snapshot.bank_account_id),
            "period_year": snapshot.period_year,
            "period_month": snapshot.period_month,
            **result.as_dict(),
        }
