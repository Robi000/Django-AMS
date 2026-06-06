from __future__ import annotations

import csv
from datetime import date
from io import StringIO

from apps.finance.models import (
    BalanceSnapshot,
    ExpenseTransaction,
    IncomeTransaction,
)

from .finance_reporting_service import FinanceReportingService
from .governance_validation_service import GovernanceValidationService
from .reconciliation_service import ReconciliationService


class FinanceExportService:
    """Safe CSV export helpers for finance operations."""

    @staticmethod
    def _csv_response(rows: list[dict[str, object]]) -> str:
        """Render list-of-dicts into CSV text."""
        output = StringIO()
        if not rows:
            return ""
        writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
        return output.getvalue()

    @classmethod
    def export_income(
        cls,
        *,
        actor,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> str:
        """Export finalized income rows to CSV."""
        GovernanceValidationService.require_finance_manager(actor)
        queryset = IncomeTransaction.objects.select_related(
            "category",
            "bank_account",
        ).all()
        if start_date and end_date:
            queryset = queryset.filter(
                payment_date__range=(start_date, end_date)
            )
        rows = [
            {
                "transaction_code": item.transaction_code,
                "payer_name": item.payer_name,
                "amount": item.amount,
                "category": item.category.name,
                "bank_account": item.bank_account.account_name,
                "payment_date": item.payment_date,
                "status": item.status,
            }
            for item in queryset.order_by("payment_date", "transaction_code")
        ]
        return cls._csv_response(rows)

    @classmethod
    def export_expenses(
        cls,
        *,
        actor,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> str:
        """Export expense rows to CSV."""
        GovernanceValidationService.require_finance_manager(actor)
        queryset = ExpenseTransaction.objects.select_related(
            "category",
            "bank_from",
        ).all()
        if start_date and end_date:
            queryset = queryset.filter(
                finalized_at__date__range=(start_date, end_date)
            )
        rows = [
            {
                "transaction_code": item.transaction_code,
                "receiver_name": item.receiver_name,
                "amount": item.amount,
                "category": item.category.name,
                "bank_account": item.bank_from.account_name,
                "status": item.status,
                "finalized_at": item.finalized_at,
            }
            for item in queryset.order_by("created_at", "transaction_code")
        ]
        return cls._csv_response(rows)

    @classmethod
    def export_monthly_summary(
        cls,
        *,
        actor,
        bank_account,
        start_date: date,
        end_date: date,
    ) -> str:
        """Export monthly report summary rows to CSV."""
        GovernanceValidationService.require_finance_manager(actor)
        report = FinanceReportingService.generate_monthly_report(
            bank_account=bank_account,
            start_date=start_date,
            end_date=end_date,
        )
        rows = [
            {
                "metric": "opening_balance",
                "value": report["opening_balance"],
            },
            {"metric": "total_income", "value": report["total_income"]},
            {"metric": "total_expenses", "value": report["total_expenses"]},
            {
                "metric": "total_adjustments",
                "value": report["total_adjustments"],
            },
            {"metric": "closing_balance", "value": report["closing_balance"]},
        ]
        return cls._csv_response(rows)

    @classmethod
    def export_reconciliation(
        cls,
        *,
        actor,
        snapshot: BalanceSnapshot,
    ) -> str:
        """Export reconciliation result as CSV."""
        GovernanceValidationService.require_finance_manager(actor)
        report = ReconciliationService.generate_reconciliation_report(
            snapshot=snapshot,
        )
        rows = [
            {
                "snapshot_id": report["snapshot_id"],
                "is_reconciled": report["is_reconciled"],
                "expected_closing_balance": report["expected_closing_balance"],
                "actual_closing_balance": report["actual_closing_balance"],
                "discrepancies": "; ".join(report["discrepancies"]),
            }
        ]
        return cls._csv_response(rows)

    @classmethod
    def export_membership_payments(
        cls,
        *,
        actor,
        start_date: date,
        end_date: date,
    ) -> str:
        """Export membership payment summary as CSV."""
        GovernanceValidationService.require_finance_manager(actor)
        summary = FinanceReportingService.generate_membership_payment_summary(
            start_date=start_date,
            end_date=end_date,
        )
        return cls._csv_response([summary])
