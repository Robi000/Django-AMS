from __future__ import annotations

import calendar
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.finance.models import (
    BalanceSnapshot,
    BankAccount,
    FinanceAuditAction,
)

from .balance_snapshot_service import BalanceSnapshotService
from .finance_audit_service import FinanceAuditService
from .finance_summary_service import FinanceSummaryService
from .governance_validation_service import GovernanceValidationService
from .reconciliation_service import ReconciliationService


@dataclass(frozen=True)
class MonthlyClosingResult:
    """Monthly close result returned by the service layer."""

    snapshot: BalanceSnapshot
    reconciliation: dict[str, object]


class MonthlyClosingService:
    """Officially closes finance months and locks snapshots."""

    @staticmethod
    def _month_bounds(*, year: int, month: int):
        start = BalanceSnapshotService.snapshot_date_for(
            year=year,
            month=month,
        )
        end = start.replace(day=calendar.monthrange(year, month)[1])
        return start, end

    @classmethod
    def validate_month_not_closed(
        cls,
        *,
        bank_account: BankAccount,
        year: int,
        month: int,
    ) -> None:
        """Block duplicate official monthly closures."""
        snapshot_date, _end = cls._month_bounds(year=year, month=month)
        if BalanceSnapshot.objects.filter(
            bank_account=bank_account,
            snapshot_date=snapshot_date,
        ).exists():
            raise ValidationError("This finance month is already closed.")

    @classmethod
    def calculate_month_totals(
        cls,
        *,
        bank_account: BankAccount,
        year: int,
        month: int,
    ) -> dict[str, object]:
        """Return finalized transaction totals for a period."""
        start, end = cls._month_bounds(year=year, month=month)
        return FinanceSummaryService.get_monthly_financial_summary(
            bank_account=bank_account,
            start_date=start,
            end_date=end,
        )

    @classmethod
    @transaction.atomic
    def close_month(
        cls,
        *,
        bank_account: BankAccount,
        year: int,
        month: int,
        actor=None,
        generated_by_system: bool = False,
    ) -> MonthlyClosingResult:
        """Create immutable snapshot and reconciliation for a closed month."""
        if not generated_by_system:
            GovernanceValidationService.require_finance_manager(actor)
        locked_bank = BankAccount.objects.select_for_update().get(
            pk=bank_account.pk
        )
        cls.validate_month_not_closed(
            bank_account=locked_bank,
            year=year,
            month=month,
        )
        totals = cls.calculate_month_totals(
            bank_account=locked_bank,
            year=year,
            month=month,
        )
        snapshot_date, _end = cls._month_bounds(year=year, month=month)
        snapshot = BalanceSnapshotService.create_snapshot(
            bank_account=locked_bank,
            snapshot_date=snapshot_date,
            total_income=totals["total_income"],
            total_expense=totals["total_expenses"],
            total_adjustments=totals["total_adjustments"],
            generated_by_system=generated_by_system,
        )
        reconciliation = ReconciliationService.generate_reconciliation_report(
            snapshot=snapshot,
        )
        FinanceAuditService.log_event(
            action=FinanceAuditAction.BALANCE_CHANGED,
            actor=actor,
            bank_account=locked_bank,
            metadata={
                "event": "monthly_closed",
                "snapshot_id": str(snapshot.id),
                "year": year,
                "month": month,
                "reconciled": reconciliation["is_reconciled"],
            },
        )
        return MonthlyClosingResult(
            snapshot=snapshot,
            reconciliation=reconciliation,
        )
