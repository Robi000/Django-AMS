from __future__ import annotations

from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CommitteeProfile, User
from apps.approvals.models import ApprovalRule, ApprovalVote
from apps.approvals.services import vote_submission_service
from apps.finance.exceptions import InsufficientBalance
from apps.finance.models import (
    AdjustmentStatus,
    BalanceMovement,
    BankAccount,
    ExpenseStatus,
    FinanceApprovalRecord,
    FinanceAuditAction,
    FinanceAuditLog,
    FinanceCategory,
    FinanceTransactionType,
    IncomeStatus,
    Receipt,
)
from apps.finance.services import (
    BalanceService,
    ExpenseService,
    FinanceExportService,
    IncomeService,
    MonthlyClosingService,
    ReconciliationService,
)
from apps.finance.services.snapshot_service import SnapshotService
from apps.finance.tasks import verify_reconciliation_snapshots


def make_user(email: str) -> User:
    return User.objects.create_user(email=email, password="StrongerPass123!")


def make_committee_user(email: str, position: str) -> User:
    user = make_user(email)
    CommitteeProfile.objects.create(user=user, position=position)
    user.refresh_from_db()
    return user


@pytest.fixture()
def finance_user() -> User:
    return make_committee_user(
        "finance-manager@example.com",
        CommitteeProfile.Position.FINANCE,
    )


@pytest.fixture()
def president_user() -> User:
    return make_committee_user(
        "finance-president@example.com",
        CommitteeProfile.Position.PRESIDENT,
    )


@pytest.fixture()
def accountant_user() -> User:
    return make_committee_user(
        "finance-accountant@example.com",
        CommitteeProfile.Position.ACCOUNTANT,
    )


@pytest.fixture()
def income_category() -> FinanceCategory:
    return FinanceCategory.objects.create(
        name="Donation",
        transaction_type=FinanceTransactionType.INCOME,
        description="Donated funds.",
    )


@pytest.fixture()
def expense_category() -> FinanceCategory:
    return FinanceCategory.objects.create(
        name="Field Expense",
        transaction_type=FinanceTransactionType.EXPENSE,
        description="Field operations.",
    )


@pytest.fixture()
def bank_account() -> BankAccount:
    return BankAccount.objects.create(
        bank_name="Commercial Bank",
        account_name="Environmental AMS",
        account_number_masked="****1234",
        currency="ETB",
        opening_balance=Decimal("1000.00"),
    )


@pytest.mark.django_db
def test_income_finalization_increases_balance_and_generates_receipt(
    finance_user,
    income_category,
    bank_account,
):
    income = IncomeService.create_income(
        actor=finance_user,
        payer_name="Green Donor",
        amount=Decimal("125.555"),
        category=income_category,
        bank_account=bank_account,
        reference_number="DON-1",
    )

    finalized = IncomeService.finalize_income(
        income=income,
        actor=finance_user,
    )
    bank_account.refresh_from_db()
    finalized.refresh_from_db()

    assert finalized.status == IncomeStatus.FINALIZED
    assert finalized.amount == Decimal("125.56")
    assert bank_account.current_balance == Decimal("1125.56")
    assert bank_account.available_balance == Decimal("1125.56")
    assert finalized.receipt is not None
    assert finalized.receipt.receipt_number.startswith(
        f"RCP-{timezone.localdate().year}-"
    )


@pytest.mark.django_db
def test_finalized_income_is_immutable(
    finance_user,
    income_category,
    bank_account,
):
    income = IncomeService.create_income(
        actor=finance_user,
        payer_name="Immutable Donor",
        amount=Decimal("50.00"),
        category=income_category,
        bank_account=bank_account,
    )
    finalized = IncomeService.finalize_income(
        income=income,
        actor=finance_user,
    )

    finalized.amount = Decimal("60.00")

    with pytest.raises(ValidationError):
        finalized.save()

    with pytest.raises(ValidationError):
        finalized.delete()


@pytest.mark.django_db
def test_bank_balance_cannot_be_edited_manually(bank_account):
    bank_account.current_balance = Decimal("9999.00")

    with pytest.raises(ValidationError):
        bank_account.save()


@pytest.mark.django_db
def test_expense_submission_creates_approval_without_changing_balance(
    finance_user,
    president_user,
    accountant_user,
    expense_category,
    bank_account,
):
    expense = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Field Supplier",
        amount=Decimal("200.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Approved field supplies.",
    )
    bank_account.refresh_from_db()

    assert expense.status == ExpenseStatus.PENDING_APPROVAL
    assert bank_account.current_balance == Decimal("1000.00")
    assert FinanceApprovalRecord.objects.filter(
        expense_transaction=expense,
    ).exists()
    assert FinanceAuditLog.objects.filter(
        expense_transaction=expense,
        action=FinanceAuditAction.EXPENSE_SUBMITTED,
    ).exists()


@pytest.mark.django_db
def test_pending_expense_cannot_be_finalized_without_approval(
    finance_user,
    president_user,
    accountant_user,
    expense_category,
    bank_account,
):
    expense = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Pending Supplier",
        amount=Decimal("100.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Pending approval.",
    )

    with pytest.raises(ValidationError):
        ExpenseService.finalize_expense(expense=expense, actor=finance_user)


@pytest.mark.django_db
def test_rejected_expense_does_not_change_balance(
    finance_user,
    president_user,
    accountant_user,
    expense_category,
    bank_account,
):
    expense = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Rejected Supplier",
        amount=Decimal("100.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Rejected expense.",
    )
    approval_request = expense.approval_records.get().approval_request

    vote_submission_service(
        approval_request=approval_request,
        voter=president_user,
        decision=ApprovalVote.Decision.REJECT,
    )
    expense.refresh_from_db()
    bank_account.refresh_from_db()

    assert expense.status == ExpenseStatus.REJECTED
    assert bank_account.current_balance == Decimal("1000.00")
    assert not Receipt.objects.filter(expense_transaction=expense).exists()
    assert not BalanceMovement.objects.filter(
        expense_transaction=expense
    ).exists()


@pytest.mark.django_db
def test_approved_expense_finalizes_and_decreases_balance(
    finance_user,
    president_user,
    accountant_user,
    expense_category,
    bank_account,
):
    expense = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Approved Supplier",
        amount=Decimal("300.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Approved training supplies.",
    )
    approval_request = expense.approval_records.get().approval_request

    for voter in (president_user, finance_user, accountant_user):
        vote_submission_service(
            approval_request=approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )

    expense.refresh_from_db()
    bank_account.refresh_from_db()

    assert expense.status == ExpenseStatus.FINALIZED
    assert expense.finalized_at is not None
    assert bank_account.current_balance == Decimal("700.00")
    assert bank_account.available_balance == Decimal("700.00")
    assert Receipt.objects.filter(expense_transaction=expense).exists()
    assert BalanceMovement.objects.filter(expense_transaction=expense).exists()
    assert FinanceAuditLog.objects.filter(
        expense_transaction=expense,
        action=FinanceAuditAction.TRANSACTION_FINALIZED,
    ).exists()


@pytest.mark.django_db
def test_overdraw_expense_is_blocked(
    finance_user,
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


@pytest.mark.django_db
def test_negative_interest_adjustment_cannot_overdraw(
    finance_user,
    bank_account,
):
    adjustment = bank_account.interest_adjustments.create(
        amount=Decimal("-1000.01"),
        reason="Correction that would overdraw.",
        created_by=finance_user,
        status=AdjustmentStatus.APPROVED,
    )

    with pytest.raises(InsufficientBalance):
        BalanceService.apply_interest_adjustment(
            adjustment=adjustment,
            finalized_by=finance_user,
        )


@pytest.mark.django_db
def test_receipt_numbers_are_unique(
    finance_user,
    income_category,
    bank_account,
):
    first = IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="First Donor",
            amount=Decimal("10.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )
    second = IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="Second Donor",
            amount=Decimal("20.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )

    assert Receipt.objects.count() == 2
    assert first.receipt.receipt_number != second.receipt.receipt_number
    assert first.receipt.receipt_number.startswith(
        f"RCP-{timezone.localdate().year}-{timezone.localdate().month:02d}-"
    )


@pytest.mark.django_db
def test_monthly_snapshot_is_immutable(
    finance_user,
    income_category,
    bank_account,
):
    IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="Snapshot Donor",
            amount=Decimal("100.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )
    snapshot = SnapshotService.generate_monthly_snapshot(
        bank_account=bank_account,
        snapshot_date=timezone.localdate(),
    )

    snapshot.closing_balance = Decimal("0.00")

    with pytest.raises(ValidationError):
        snapshot.save()


@pytest.mark.django_db
def test_monthly_closing_creates_immutable_snapshot_and_reconciles(
    finance_user,
    president_user,
    accountant_user,
    income_category,
    expense_category,
    bank_account,
):
    IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="Monthly Donor",
            amount=Decimal("500.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )
    expense = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Monthly Supplier",
        amount=Decimal("125.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Monthly closing expense.",
    )
    approval_request = expense.approval_records.get().approval_request
    for voter in (president_user, finance_user, accountant_user):
        vote_submission_service(
            approval_request=approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )

    today = timezone.localdate()
    result = MonthlyClosingService.close_month(
        bank_account=bank_account,
        year=today.year,
        month=today.month,
        actor=finance_user,
    )
    snapshot = result.snapshot

    assert snapshot.period_year == today.year
    assert snapshot.period_month == today.month
    assert snapshot.opening_balance == Decimal("1000.00")
    assert snapshot.total_income == Decimal("500.00")
    assert snapshot.total_expense == Decimal("125.00")
    assert snapshot.closing_balance == Decimal("1375.00")
    assert result.reconciliation["is_reconciled"] is True

    with pytest.raises(ValidationError):
        MonthlyClosingService.close_month(
            bank_account=bank_account,
            year=today.year,
            month=today.month,
            actor=finance_user,
        )


@pytest.mark.django_db
def test_monthly_closing_includes_only_finalized_transactions(
    finance_user,
    income_category,
    expense_category,
    bank_account,
):
    IncomeService.create_income(
        actor=finance_user,
        payer_name="Pending Donor",
        amount=Decimal("999.00"),
        category=income_category,
        bank_account=bank_account,
    )
    ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Draft Supplier",
        amount=Decimal("50.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Draft expense.",
        submit_for_approval=False,
    )
    today = timezone.localdate()
    result = MonthlyClosingService.close_month(
        bank_account=bank_account,
        year=today.year,
        month=today.month,
        actor=finance_user,
    )

    assert result.snapshot.total_income == Decimal("0.00")
    assert result.snapshot.total_expense == Decimal("0.00")
    assert result.snapshot.closing_balance == Decimal("1000.00")


@pytest.mark.django_db
def test_reconciliation_detects_corrupted_snapshot_totals(
    finance_user,
    income_category,
    bank_account,
):
    IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="Reconciliation Donor",
            amount=Decimal("25.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )
    today = timezone.localdate()
    result = MonthlyClosingService.close_month(
        bank_account=bank_account,
        year=today.year,
        month=today.month,
        actor=finance_user,
    )
    snapshot = result.snapshot
    type(snapshot).objects.filter(pk=snapshot.pk).update(
        total_income=Decimal("0.00")
    )
    snapshot.refresh_from_db()

    report = ReconciliationService.generate_reconciliation_report(
        snapshot=snapshot
    )

    assert report["is_reconciled"] is False
    assert report["discrepancies"]


@pytest.mark.django_db
def test_finance_export_service_generates_income_csv(
    finance_user,
    income_category,
    bank_account,
):
    IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="CSV Donor",
            amount=Decimal("40.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )
    today = timezone.localdate()

    csv_text = FinanceExportService.export_income(
        actor=finance_user,
        start_date=today.replace(day=1),
        end_date=today,
    )

    assert "transaction_code,payer_name,amount" in csv_text
    assert "CSV Donor" in csv_text


@pytest.mark.django_db
def test_finance_csv_export_api_requires_authorized_user():
    user = make_user("finance-export-blocked@example.com")
    client = APIClient()
    client.force_authenticate(user)
    today = timezone.localdate()

    response = client.get(
        reverse("finance-csv-export", kwargs={"version": "v1"}),
        {
            "export_type": "income",
            "start_date": today.replace(day=1).isoformat(),
            "end_date": today.isoformat(),
        },
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_finance_monthly_summary_and_closing_api(
    finance_user,
    income_category,
    bank_account,
):
    IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="API Summary Donor",
            amount=Decimal("60.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )
    today = timezone.localdate()
    client = APIClient()
    client.force_authenticate(finance_user)

    summary_response = client.get(
        reverse("finance-monthly-summary", kwargs={"version": "v1"}),
        {
            "bank_account": str(bank_account.id),
            "year": today.year,
            "month": today.month,
        },
    )
    close_response = client.post(
        reverse("finance-monthly-closing", kwargs={"version": "v1"}),
        {
            "bank_account": str(bank_account.id),
            "year": today.year,
            "month": today.month,
        },
        format="json",
    )

    assert summary_response.status_code == 200
    assert Decimal(str(summary_response.json()["total_income"])) == Decimal(
        "60.00"
    )
    assert close_response.status_code == 201
    assert close_response.json()["reconciliation"]["is_reconciled"] is True


@pytest.mark.django_db
def test_reconciliation_task_reports_failures(
    finance_user,
    income_category,
    bank_account,
):
    IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="Task Donor",
            amount=Decimal("33.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )
    today = timezone.localdate()
    result = MonthlyClosingService.close_month(
        bank_account=bank_account,
        year=today.year,
        month=today.month,
        actor=finance_user,
    )
    type(result.snapshot).objects.filter(pk=result.snapshot.pk).update(
        closing_balance=Decimal("0.00")
    )

    task_result = verify_reconciliation_snapshots()

    assert task_result["checked"] >= 1
    assert task_result["failed"] >= 1


@pytest.mark.django_db
def test_member_cannot_create_income_via_service(
    income_category,
    bank_account,
):
    member_user = make_user("finance-member@example.com")

    with pytest.raises(PermissionDenied):
        IncomeService.create_income(
            actor=member_user,
            payer_name="Blocked",
            amount=Decimal("10.00"),
            category=income_category,
            bank_account=bank_account,
        )


@pytest.mark.django_db
def test_finance_api_create_finalize_and_filter_income(
    finance_user,
    income_category,
    bank_account,
):
    client = APIClient()
    client.force_authenticate(finance_user)

    create_response = client.post(
        reverse("finance-income-list", kwargs={"version": "v1"}),
        {
            "payer_name": "API Donor",
            "amount": "75.00",
            "category": str(income_category.id),
            "bank_account": str(bank_account.id),
            "reference_number": "API-INC-1",
        },
        format="json",
    )
    income_id = create_response.json()["id"]
    finalize_response = client.post(
        reverse(
            "finance-income-finalize",
            kwargs={"version": "v1", "pk": income_id},
        ),
        {},
        format="json",
    )
    list_response = client.get(
        reverse("finance-income-list", kwargs={"version": "v1"}),
        {"status": IncomeStatus.FINALIZED},
    )

    assert create_response.status_code == 201
    assert finalize_response.status_code == 200
    assert finalize_response.json()["status"] == IncomeStatus.FINALIZED
    assert list_response.status_code == 200
    assert list_response.json()["count"] == 1


@pytest.mark.django_db
def test_non_finance_user_cannot_access_finance_api():
    user = make_user("no-finance-api@example.com")
    client = APIClient()
    client.force_authenticate(user)

    response = client.get(
        reverse("finance-income-list", kwargs={"version": "v1"})
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_finance_api_creates_draft_then_submits_and_votes_expense(
    finance_user,
    president_user,
    accountant_user,
    expense_category,
    bank_account,
):
    client = APIClient()
    client.force_authenticate(finance_user)

    create_response = client.post(
        reverse("finance-expense-list", kwargs={"version": "v1"}),
        {
            "receiver_name": "API Supplier",
            "amount": "125.00",
            "category": str(expense_category.id),
            "bank_from": str(bank_account.id),
            "reason": "API workflow expense.",
        },
        format="json",
    )
    expense_id = create_response.json()["id"]
    submit_response = client.post(
        reverse(
            "finance-expense-submit-approval",
            kwargs={"version": "v1", "pk": expense_id},
        ),
        {},
        format="json",
    )
    approval_id = submit_response.json()["approval_request_id"]
    pending_response = client.get(
        reverse("finance-workflow-pending-approvals", kwargs={"version": "v1"})
    )

    assert create_response.status_code == 201
    assert create_response.json()["status"] == ExpenseStatus.DRAFT
    assert submit_response.status_code == 201
    assert pending_response.status_code == 200
    assert pending_response.json()[0]["id"] == approval_id

    for voter in (president_user, finance_user, accountant_user):
        client.force_authenticate(voter)
        vote_response = client.post(
            reverse("finance-workflow-vote", kwargs={"version": "v1"}),
            {
                "approval_request": approval_id,
                "decision": ApprovalVote.Decision.APPROVE,
            },
            format="json",
        )
        assert vote_response.status_code == 201

    finalized_response = client.get(
        reverse("finance-workflow-finalized-records", kwargs={"version": "v1"})
    )
    bank_account.refresh_from_db()

    assert finalized_response.status_code == 200
    assert finalized_response.json()["expenses"][0]["id"] == expense_id
    assert bank_account.current_balance == Decimal("875.00")


@pytest.mark.django_db
def test_finance_approval_record_is_immutable_after_resolution(
    finance_user,
    president_user,
    accountant_user,
    expense_category,
    bank_account,
):
    expense = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Immutable Approval Supplier",
        amount=Decimal("80.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Approval record immutability.",
    )
    record = expense.approval_records.get()
    approval_request = record.approval_request

    for voter in (president_user, finance_user, accountant_user):
        vote_submission_service(
            approval_request=approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )

    record.refresh_from_db()
    record.final_status = ExpenseStatus.APPROVED

    with pytest.raises(ValidationError):
        record.save()

    with pytest.raises(ValidationError):
        record.delete()


@pytest.mark.django_db
def test_second_approved_expense_cannot_overdraw_after_balance_changes(
    finance_user,
    president_user,
    accountant_user,
    expense_category,
    bank_account,
):
    first = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="First Supplier",
        amount=Decimal("700.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="First large expense.",
    )
    second = ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Second Supplier",
        amount=Decimal("700.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Second large expense.",
    )

    for voter in (president_user, finance_user, accountant_user):
        vote_submission_service(
            approval_request=first.approval_records.get().approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )

    second_request = second.approval_records.get().approval_request
    vote_submission_service(
        approval_request=second_request,
        voter=president_user,
        decision=ApprovalVote.Decision.APPROVE,
    )
    vote_submission_service(
        approval_request=second_request,
        voter=finance_user,
        decision=ApprovalVote.Decision.APPROVE,
    )

    with pytest.raises(InsufficientBalance):
        vote_submission_service(
            approval_request=second_request,
            voter=accountant_user,
            decision=ApprovalVote.Decision.APPROVE,
        )

    bank_account.refresh_from_db()
    second.refresh_from_db()

    assert bank_account.current_balance == Decimal("300.00")
    assert second.status == ExpenseStatus.PENDING_APPROVAL


@pytest.mark.django_db
def test_finance_approval_rule_requires_finance_positions():
    rule = ApprovalRule.objects.filter(
        action_type=ApprovalRule.ActionType.FINANCE_TRANSACTION,
        is_active=True,
    ).first()
    if rule is None:
        from apps.approvals.services import get_active_rule

        rule = get_active_rule(ApprovalRule.ActionType.FINANCE_TRANSACTION)

    assert rule.required_approvals == 3
    assert set(rule.required_positions) == {
        CommitteeProfile.Position.PRESIDENT,
        CommitteeProfile.Position.FINANCE,
        CommitteeProfile.Position.ACCOUNTANT,
    }
