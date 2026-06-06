from __future__ import annotations

from django.utils import timezone

from config.celery import app

from .models import BalanceSnapshot, BankAccount, Receipt
from .services.monthly_closing_service import MonthlyClosingService
from .services.receipt_generation_service import ReceiptGenerationService
from .services.reconciliation_service import ReconciliationService
from .services.snapshot_service import SnapshotService


@app.task(name="finance.generate_monthly_balance_snapshots")
def generate_monthly_balance_snapshots() -> int:
    """Generate monthly snapshots for active bank accounts."""
    today = timezone.localdate()
    created = 0
    for bank_account in BankAccount.objects.filter(is_active=True):
        if bank_account.balance_snapshots.filter(
            snapshot_date=today.replace(day=1),
        ).exists():
            continue
        SnapshotService.generate_monthly_snapshot(
            bank_account=bank_account,
            snapshot_date=today,
        )
        created += 1
    return created


@app.task(name="finance.monthly_auto_closing_reminder")
def monthly_auto_closing_reminder() -> dict[str, int]:
    """Return counts for open bank accounts needing month-end review."""
    today = timezone.localdate()
    prior_month = today.month - 1 or 12
    year = today.year if today.month > 1 else today.year - 1
    pending = BankAccount.objects.filter(is_active=True).exclude(
        balance_snapshots__period_year=year,
        balance_snapshots__period_month=prior_month,
    )
    return {
        "year": year,
        "month": prior_month,
        "pending_count": pending.count(),
    }


@app.task(name="finance.close_previous_month_for_active_banks")
def close_previous_month_for_active_banks() -> int:
    """Idempotently close the previous month for active bank accounts."""
    today = timezone.localdate()
    month = today.month - 1 or 12
    year = today.year if today.month > 1 else today.year - 1
    closed = 0
    system_user = None
    for bank_account in BankAccount.objects.filter(is_active=True):
        if bank_account.balance_snapshots.filter(
            period_year=year,
            period_month=month,
        ).exists():
            continue
        MonthlyClosingService.close_month(
            bank_account=bank_account,
            year=year,
            month=month,
            actor=system_user,
            generated_by_system=True,
        )
        closed += 1
    return closed


@app.task(name="finance.verify_reconciliation_snapshots")
def verify_reconciliation_snapshots() -> dict[str, int]:
    """Verify reconciliation for all snapshots and report failures."""
    checked = 0
    failed = 0
    for snapshot in BalanceSnapshot.objects.select_related("bank_account"):
        checked += 1
        result = ReconciliationService.reconcile_month(snapshot=snapshot)
        if not result.is_reconciled:
            failed += 1
    return {"checked": checked, "failed": failed}


@app.task(name="finance.generate_scheduled_export_placeholder")
def generate_scheduled_export_placeholder() -> str:
    """Placeholder for future scheduled export delivery."""
    return "scheduled-export-ready"


@app.task(name="finance.generate_receipt_pdf_placeholder")
def generate_receipt_pdf_placeholder(receipt_id: str) -> bool:
    """Idempotent placeholder for receipt PDF generation."""
    receipt = Receipt.objects.filter(pk=receipt_id).first()
    if receipt is None:
        return False
    ReceiptGenerationService.generate_receipt_file_placeholder(receipt)
    return True
