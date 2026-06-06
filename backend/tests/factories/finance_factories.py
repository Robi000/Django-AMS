from __future__ import annotations

from decimal import Decimal

import factory
from django.utils import timezone

from apps.finance.models import (
    BankAccount,
    ExpenseStatus,
    ExpenseTransaction,
    FinanceCategory,
    FinanceTransactionType,
    IncomeStatus,
    IncomeTransaction,
    PaymentMethod,
    Receipt,
    ReceiptTransactionType,
)

from .accounts_factories import CommitteeUserFactory
from .members_factories import MemberFactory


class FinanceCategoryFactory(factory.django.DjangoModelFactory):
    """Finance category for income by default."""

    class Meta:
        model = FinanceCategory
        django_get_or_create = ("name", "transaction_type")

    name = "Donation"
    transaction_type = FinanceTransactionType.INCOME
    is_active = True


class ExpenseCategoryFactory(FinanceCategoryFactory):
    """Finance category for expenses."""

    name = "Field Expense"
    transaction_type = FinanceTransactionType.EXPENSE


class BankAccountFactory(factory.django.DjangoModelFactory):
    """Association bank account with service-managed opening balance."""

    class Meta:
        model = BankAccount

    bank_name = "Commercial Bank"
    account_name = "Environmental AMS"
    account_number_masked = "****1234"
    currency = "ETB"
    opening_balance = Decimal("1000.00")


class IncomeTransactionFactory(factory.django.DjangoModelFactory):
    """Income transaction in a valid pending state by default."""

    class Meta:
        model = IncomeTransaction

    transaction_code = factory.Sequence(lambda n: f"INC-2026-{n:04d}")
    payer_name = factory.Sequence(lambda n: f"Payer {n}")
    related_member = factory.SubFactory(MemberFactory)
    amount = Decimal("100.00")
    category = factory.SubFactory(FinanceCategoryFactory)
    bank_account = factory.SubFactory(BankAccountFactory)
    payment_date = factory.LazyFunction(timezone.localdate)
    payment_method = PaymentMethod.MANUAL_BANK_TRANSFER
    reference_number = factory.Sequence(lambda n: f"REF-{n}")
    status = IncomeStatus.PENDING


class ExpenseTransactionFactory(factory.django.DjangoModelFactory):
    """Expense transaction in a valid draft state by default."""

    class Meta:
        model = ExpenseTransaction

    transaction_code = factory.Sequence(lambda n: f"EXP-2026-{n:04d}")
    receiver_name = factory.Sequence(lambda n: f"Supplier {n}")
    amount = Decimal("100.00")
    category = factory.SubFactory(ExpenseCategoryFactory)
    bank_from = factory.SubFactory(BankAccountFactory)
    reason = "Governance-approved field expense."
    available_balance_at_request = Decimal("1000.00")
    status = ExpenseStatus.DRAFT


class ReceiptFactory(factory.django.DjangoModelFactory):
    """Immutable receipt linked to an income transaction."""

    class Meta:
        model = Receipt

    receipt_number = factory.Sequence(lambda n: f"RCP-2026-05-{n:04d}")
    transaction_type = ReceiptTransactionType.INCOME
    income_transaction = factory.SubFactory(IncomeTransactionFactory)
    generated_at = factory.LazyFunction(timezone.now)
    generated_by = factory.SubFactory(CommitteeUserFactory)
