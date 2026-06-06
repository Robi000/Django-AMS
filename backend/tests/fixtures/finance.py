from __future__ import annotations

from decimal import Decimal

import pytest

from apps.finance.services import ExpenseService, IncomeService
from tests.factories.finance_factories import (
    BankAccountFactory,
    ExpenseCategoryFactory,
    FinanceCategoryFactory,
)


@pytest.fixture()
def bank_account():
    """Association bank account with opening balance."""
    return BankAccountFactory(opening_balance=Decimal("1000.00"))


@pytest.fixture()
def income_category():
    """Income finance category."""
    return FinanceCategoryFactory()


@pytest.fixture()
def expense_category():
    """Expense finance category."""
    return ExpenseCategoryFactory()


@pytest.fixture()
def finalized_income(finance_user, income_category, bank_account):
    """Finalized income that has affected balance and generated a receipt."""
    income = IncomeService.create_income(
        actor=finance_user,
        payer_name="Fixture Donor",
        amount=Decimal("100.00"),
        category=income_category,
        bank_account=bank_account,
    )
    return IncomeService.finalize_income(income=income, actor=finance_user)


@pytest.fixture()
def draft_expense(finance_user, expense_category, bank_account):
    """Draft expense that has not touched balance."""
    return ExpenseService.create_expense(
        actor=finance_user,
        receiver_name="Fixture Supplier",
        amount=Decimal("100.00"),
        category=expense_category,
        bank_from=bank_account,
        reason="Fixture governance expense.",
        submit_for_approval=False,
    )
