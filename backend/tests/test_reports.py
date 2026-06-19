from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CommitteeProfile, User
from apps.approvals.models import ApprovalRequest, ApprovalRule
from apps.core.choices import ApprovalStatus, MembershipStatus
from apps.finance.models import (
    BankAccount,
    FinanceCategory,
    FinanceTransactionType,
)
from apps.finance.services import IncomeService
from apps.members.models import Member, MembershipType
from apps.reports.services.analytics_service import AnalyticsService


def make_user(email: str) -> User:
    return User.objects.create_user(email=email, password="StrongerPass123!")


def make_committee_user(email: str, position: str) -> User:
    user = make_user(email)
    CommitteeProfile.objects.create(user=user, position=position)
    user.refresh_from_db()
    return user


@pytest.fixture()
def committee_user() -> User:
    return make_committee_user(
        "reports-secretary@example.com",
        CommitteeProfile.Position.SECRETARY,
    )


@pytest.fixture()
def finance_user() -> User:
    return make_committee_user(
        "reports-finance@example.com",
        CommitteeProfile.Position.FINANCE,
    )


@pytest.fixture()
def membership_type() -> MembershipType:
    return MembershipType.objects.create(
        name="Regular",
        fee_amount=Decimal("100.00"),
        validity_period_months=12,
    )


@pytest.fixture()
def free_membership_type() -> MembershipType:
    return MembershipType.objects.create(
        name="Research Partner",
        fee_amount=Decimal("0.00"),
        validity_period_months=12,
        requires_payment=False,
    )


@pytest.fixture()
def income_category() -> FinanceCategory:
    return FinanceCategory.objects.create(
        name="Donation",
        transaction_type=FinanceTransactionType.INCOME,
    )


@pytest.fixture()
def bank_account() -> BankAccount:
    return BankAccount.objects.create(
        bank_name="Reports Bank",
        account_name="Environmental AMS",
        account_number_masked="****5555",
        currency="ETB",
        opening_balance=Decimal("0.00"),
    )


@pytest.mark.django_db
def test_membership_summary_reports_free_members(
    committee_user,
    membership_type,
    free_membership_type,
):
    regular_user = make_user("regular-report@example.com")
    free_user = make_user("free-report@example.com")
    Member.objects.create(
        user=regular_user,
        membership_type=membership_type,
        status=MembershipStatus.ACTIVE,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )
    Member.objects.create(
        user=free_user,
        membership_type=free_membership_type,
        status=MembershipStatus.ACTIVE,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )

    client = APIClient()
    client.force_authenticate(committee_user)
    response = client.get(
        reverse("reports-membership-summary", kwargs={"version": "v1"})
    )

    assert response.status_code == 200
    assert response.json()["totals"]["total_members"] == 2
    assert response.json()["totals"]["free_members"] == 1


@pytest.mark.django_db
def test_finance_summary_uses_finalized_transactions_only(
    finance_user,
    income_category,
    bank_account,
):
    IncomeService.create_income(
        actor=finance_user,
        payer_name="Pending Donor",
        amount=Decimal("999.00"),
        category=income_category,
        bank_account=bank_account,
    )
    IncomeService.finalize_income(
        income=IncomeService.create_income(
            actor=finance_user,
            payer_name="Finalized Donor",
            amount=Decimal("20.00"),
            category=income_category,
            bank_account=bank_account,
        ),
        actor=finance_user,
    )

    client = APIClient()
    client.force_authenticate(finance_user)
    response = client.get(
        reverse("reports-finance-monthly", kwargs={"version": "v1"})
    )

    total_income = Decimal(str(response.json()["totals"]["total_income"]))
    assert response.status_code == 200
    assert total_income == Decimal("20.00")
    assert response.json()["totals"]["income_count"] == 1


@pytest.mark.django_db
def test_dashboard_permissions_restrict_finance_dashboard(
    committee_user,
    finance_user,
):
    client = APIClient()
    client.force_authenticate(committee_user)
    blocked = client.get(
        reverse("reports-dashboard-finance", kwargs={"version": "v1"})
    )

    client.force_authenticate(finance_user)
    allowed = client.get(
        reverse("reports-dashboard-finance", kwargs={"version": "v1"})
    )

    assert blocked.status_code == 403
    assert allowed.status_code == 200
    assert "balances" in allowed.json()


@pytest.mark.django_db
def test_executive_dashboard_blocks_regular_members(committee_user):
    client = APIClient()
    client.force_authenticate(make_user("blocked-reports@example.com"))
    blocked = client.get(
        reverse("reports-dashboard-executive", kwargs={"version": "v1"})
    )

    client.force_authenticate(committee_user)
    allowed = client.get(
        reverse("reports-dashboard-executive", kwargs={"version": "v1"})
    )

    assert blocked.status_code == 403
    assert allowed.status_code == 200
    assert "pending_approvals" in allowed.json()


@pytest.mark.django_db
def test_csv_export_respects_permissions(
    committee_user,
    membership_type,
):
    member_user = make_user("export-member@example.com")
    Member.objects.create(
        user=member_user,
        membership_type=membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )
    client = APIClient()
    client.force_authenticate(make_user("export-blocked@example.com"))
    blocked = client.get(
        reverse("reports-csv-export", kwargs={"version": "v1"}),
        {"export_type": "membership"},
    )

    client.force_authenticate(committee_user)
    allowed = client.get(
        reverse("reports-csv-export", kwargs={"version": "v1"}),
        {"export_type": "membership"},
    )
    chunks = [
        chunk.decode() if isinstance(chunk, bytes) else chunk
        for chunk in allowed.streaming_content
    ]
    csv_text = "".join(chunks)

    assert blocked.status_code == 403
    assert allowed.status_code == 200
    assert allowed["X-Report-Export-Type"] == "membership"
    assert "member_number,email,membership_type" in csv_text
    assert member_user.email in csv_text
    allowed.close()


@pytest.mark.django_db
def test_approval_report_exposes_pending_governance_actions(
    committee_user,
    membership_type,
):
    member = Member.objects.create(
        user=make_user("approval-report-target@example.com"),
        membership_type=membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )
    rule = ApprovalRule.objects.create(
        name="Report Rule",
        action_type=ApprovalRule.ActionType.GENERIC,
        rule_type=ApprovalRule.RuleType.SINGLE,
        required_approvals=1,
    )
    ApprovalRequest.objects.create(
        rule=rule,
        content_type=ContentType.objects.get_for_model(Member),
        object_id=str(member.id),
        requested_by=committee_user,
        action_type=ApprovalRule.ActionType.GENERIC,
        status=ApprovalStatus.PENDING,
    )

    client = APIClient()
    client.force_authenticate(committee_user)
    response = client.get(
        reverse("reports-approvals-pending", kwargs={"version": "v1"})
    )

    assert response.status_code == 200
    assert response.json()["results"][0]["action_type"] == "generic"


def test_report_cache_reuses_calculated_metric():
    AnalyticsService.invalidate_prefix("reports:test-cache")
    calls = {"count": 0}

    def calculate():
        calls["count"] += 1
        return {"value": calls["count"]}

    first = AnalyticsService.cached_metric(
        namespace="test-cache",
        params={"scope": "reports"},
        calculator=calculate,
    )
    second = AnalyticsService.cached_metric(
        namespace="test-cache",
        params={"scope": "reports"},
        calculator=calculate,
    )

    assert first == {"value": 1}
    assert second == {"value": 1}
    assert calls["count"] == 1
