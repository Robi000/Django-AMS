from __future__ import annotations

import django_filters

from apps.finance.models import (
    BalanceSnapshot,
    ExpenseTransaction,
    FinancialAttachment,
    IncomeTransaction,
)


class IncomeTransactionFilter(django_filters.FilterSet):
    """Filter income transactions by lifecycle and accounting dimensions."""

    payment_date_after = django_filters.DateFilter(
        field_name="payment_date",
        lookup_expr="gte",
    )
    payment_date_before = django_filters.DateFilter(
        field_name="payment_date",
        lookup_expr="lte",
    )

    class Meta:
        model = IncomeTransaction
        fields = (
            "status",
            "category",
            "bank_account",
            "related_member",
            "payment_method",
        )


class ExpenseTransactionFilter(django_filters.FilterSet):
    """Filter expense transactions by approval and bank dimensions."""

    created_after = django_filters.DateTimeFilter(
        field_name="created_at",
        lookup_expr="gte",
    )
    created_before = django_filters.DateTimeFilter(
        field_name="created_at",
        lookup_expr="lte",
    )

    class Meta:
        model = ExpenseTransaction
        fields = ("status", "category", "bank_from")


class BalanceSnapshotFilter(django_filters.FilterSet):
    """Filter monthly balance checkpoints."""

    snapshot_after = django_filters.DateFilter(
        field_name="snapshot_date",
        lookup_expr="gte",
    )
    snapshot_before = django_filters.DateFilter(
        field_name="snapshot_date",
        lookup_expr="lte",
    )

    class Meta:
        model = BalanceSnapshot
        fields = ("bank_account", "generated_by_system")


class FinancialAttachmentFilter(django_filters.FilterSet):
    """Filter private finance attachments."""

    uploaded_after = django_filters.DateTimeFilter(
        field_name="uploaded_at",
        lookup_expr="gte",
    )
    uploaded_before = django_filters.DateTimeFilter(
        field_name="uploaded_at",
        lookup_expr="lte",
    )

    class Meta:
        model = FinancialAttachment
        fields = ("attachment_type", "related_income", "related_expense")
