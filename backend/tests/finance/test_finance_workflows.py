from __future__ import annotations

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.approvals.models import ApprovalVote
from apps.approvals.services import vote_submission_service
from apps.finance.exceptions import InsufficientBalance
from apps.finance.models import (
    BalanceMovement,
    BalanceSnapshot,
    ExpenseStatus,
    FinanceAuditLog,
    FinanceTransactionType,
    IncomeStatus,
    Receipt,
)
from apps.finance.services import (
    BalanceService,
    ExpenseService,
    FinanceExportService,
    FinanceReportingService,
    IncomeService,
    MonthlyClosingService,
    ReconciliationService,
)
from tests.factories.finance_factories import ExpenseTransactionFactory

pytestmark = [pytest.mark.django_db, pytest.mark.finance]


def test_income_finalization_updates_balance_and_receipt(
    finance_user,
    income_category,
    bank_account,
):
    income = IncomeService.create_income(
        actor=finance_user,
        payer_name="QA Donor",
        amount=Decimal("10.555"),
        category=income_category,
        bank_account=bank_account,
    )

    finalized = IncomeService.finalize_income(
        income=income,
        actor=finance_user,
    )
    bank_account.refresh_from_db()

    assert finalized.status == IncomeStatus.FINALIZED
    assert finalized.amount == Decimal("10.56")
    assert bank_account.current_balance == Decimal("1010.56")
    assert Receipt.objects.filter(income_transaction=finalized).exists()


def test_approved_expense_finalizes_and_rejected_expense_does_not(
    finance_user,
    president_user,
    accountant_user,
    expense_category,
    bank_account,
):
    approved = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Approved Supplier",
        amount=Decimal("100.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Approved governance expense.",
    )
    rejected = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Rejected Supplier",
        amount=Decimal("100.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Rejected governance expense.",
    )

    for voter in (president_user, finance_user, accountant_user):
        vote_submission_service(
            approval_request=approved.approval_records.get().approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )
    vote_submission_service(
        approval_request=rejected.approval_records.get().approval_request,
        voter=president_user,
        decision=ApprovalVote.Decision.REJECT,
    )
    approved.refresh_from_db()
    rejected.refresh_from_db()
    bank_account.refresh_from_db()

    assert approved.status == ExpenseStatus.FINALIZED
    assert rejected.status == ExpenseStatus.REJECTED
    assert bank_account.current_balance == Decimal("900.00")
    assert BalanceMovement.objects.filter(
        expense_transaction=approved
    ).exists()
    assert not BalanceMovement.objects.filter(
        expense_transaction=rejected
    ).exists()


def test_finalized_transactions_and_receipts_are_immutable(finalized_income):
    finalized_income.amount = Decimal("1.00")

    with pytest.raises(ValidationError):
        finalized_income.save()

    receipt = finalized_income.receipt
    receipt.receipt_number = "RCP-TAMPERED"
    with pytest.raises(ValidationError):
        receipt.save()


def test_overdraw_and_reconciliation_are_enforced(
    finance_user,
    income_category,
    expense_category,
    bank_account,
):
    with pytest.raises(ValidationError):
        ExpenseService.create_expense(
            actor=finance_user,
            receiver_name="Overdraw Supplier",
            amount=Decimal("1000.01"),
            category=expense_category,
            bank_from=bank_account,
            reason="Too expensive.",
        )

    IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="Recon Donor",
            amount=Decimal("50.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )
    today = bank_account.created_at.date()
    result = MonthlyClosingService.close_month(
        bank_account=bank_account,
        year=today.year,
        month=today.month,
        actor=finance_user,
    )
    report = ReconciliationService.generate_reconciliation_report(
        snapshot=result.snapshot
    )

    assert report["is_reconciled"] is True
    assert FinanceAuditLog.objects.exists()


def test_negative_adjustment_cannot_overdraw(finance_user, bank_account):
    adjustment = bank_account.interest_adjustments.create(
        amount=Decimal("-1000.01"),
        reason="Unsafe correction.",
        created_by=finance_user,
        status="approved",
    )

    with pytest.raises(InsufficientBalance):
        BalanceService.apply_interest_adjustment(
            adjustment=adjustment,
            finalized_by=finance_user,
        )


def test_finance_reporting_and_exports_cover_operational_outputs(
    finance_user,
    income_category,
    expense_category,
    bank_account,
):
    finalized_income = IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="Membership Donation",
            amount=Decimal("75.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )
    bank_account.refresh_from_db()
    ExpenseTransactionFactory(
        bank_from=bank_account,
        category=expense_category,
        amount=Decimal("12.00"),
        status=ExpenseStatus.FINALIZED,
        finalized_by=finance_user,
        finalized_at=finalized_income.finalized_at,
    )
    snapshot = BalanceSnapshot.objects.create(
        bank_account=bank_account,
        snapshot_date=finalized_income.payment_date,
        opening_balance=Decimal("1000.00"),
        total_income=Decimal("75.00"),
        total_expense=Decimal("0.00"),
        total_adjustments=Decimal("0.00"),
        closing_balance=bank_account.current_balance,
    )

    start_date = finalized_income.payment_date
    end_date = finalized_income.payment_date
    monthly = FinanceReportingService.generate_monthly_report(
        bank_account=bank_account,
        start_date=start_date,
        end_date=end_date,
    )
    yearly = FinanceReportingService.generate_yearly_report(
        bank_account=bank_account,
        year=start_date.year,
    )
    income_category_report = FinanceReportingService.generate_category_report(
        transaction_type=FinanceTransactionType.INCOME,
        start_date=start_date,
        end_date=end_date,
    )
    account_summary = FinanceReportingService.generate_bank_account_summary(
        bank_account=bank_account,
    )

    assert monthly["total_income"] == Decimal("75.00")
    assert yearly["income"][0]["month"] == start_date.month
    assert income_category_report["results"][0]["total"] == Decimal("75.00")
    assert account_summary["current_balance"] == bank_account.current_balance
    assert "transaction_code" in FinanceExportService.export_income(
        actor=finance_user,
        start_date=start_date,
        end_date=end_date,
    )
    assert "receiver_name" in FinanceExportService.export_expenses(
        actor=finance_user,
        start_date=start_date,
        end_date=end_date,
    )
    assert "opening_balance" in FinanceExportService.export_monthly_summary(
        actor=finance_user,
        bank_account=bank_account,
        start_date=start_date,
        end_date=end_date,
    )
    assert "snapshot_id" in FinanceExportService.export_reconciliation(
        actor=finance_user,
        snapshot=snapshot,
    )
    assert "count,total" in FinanceExportService.export_membership_payments(
        actor=finance_user,
        start_date=start_date,
        end_date=end_date,
    )
