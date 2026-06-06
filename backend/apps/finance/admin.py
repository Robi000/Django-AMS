from __future__ import annotations

from django.contrib import admin
from django.core.exceptions import ValidationError

from .models import (
    BalanceMovement,
    BalanceSnapshot,
    BankAccount,
    ExpenseTransaction,
    FinanceApprovalRecord,
    FinanceAuditLog,
    FinanceCategory,
    FinancialAttachment,
    IncomeTransaction,
    InterestAdjustment,
    Receipt,
)


class ReadOnlyFinalizedAdminMixin:
    """Prevent admin edits and deletes for finalized immutable records."""

    finalized_status = "finalized"

    def has_delete_permission(self, request, obj=None):
        if (
            obj is not None
            and getattr(obj, "status", None) == self.finalized_status
        ):
            return False
        return super().has_delete_permission(request, obj)

    def save_model(self, request, obj, form, change):
        if change and getattr(obj, "status", None) == self.finalized_status:
            raise ValidationError("Finalized finance records are immutable.")
        super().save_model(request, obj, form, change)


@admin.register(FinanceCategory)
class FinanceCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "transaction_type", "is_active")
    list_filter = ("transaction_type", "is_active")
    search_fields = ("name", "description")


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = (
        "bank_name",
        "account_name",
        "currency",
        "current_balance",
        "available_balance",
        "is_active",
    )
    list_filter = ("currency", "is_active")
    search_fields = ("bank_name", "account_name", "account_number_masked")
    readonly_fields = ("current_balance", "available_balance")


@admin.register(IncomeTransaction)
class IncomeTransactionAdmin(ReadOnlyFinalizedAdminMixin, admin.ModelAdmin):
    list_display = (
        "transaction_code",
        "payer_name",
        "amount",
        "category",
        "bank_account",
        "status",
        "payment_date",
    )
    list_filter = ("status", "category", "bank_account", "payment_method")
    search_fields = (
        "transaction_code",
        "payer_name",
        "reference_number",
        "fs_number",
        "tin_number",
    )
    readonly_fields = (
        "transaction_code",
        "receipt",
        "finalized_at",
        "finalized_by",
        "created_at",
        "updated_at",
    )
    date_hierarchy = "payment_date"


@admin.register(ExpenseTransaction)
class ExpenseTransactionAdmin(ReadOnlyFinalizedAdminMixin, admin.ModelAdmin):
    list_display = (
        "transaction_code",
        "receiver_name",
        "amount",
        "category",
        "bank_from",
        "status",
        "created_at",
    )
    list_filter = ("status", "category", "bank_from")
    search_fields = (
        "transaction_code",
        "receiver_name",
        "contract_number",
        "approval_document_number",
        "reason",
    )
    readonly_fields = (
        "transaction_code",
        "available_balance_at_request",
        "finalized_at",
        "finalized_by",
        "created_at",
        "updated_at",
    )


@admin.register(InterestAdjustment)
class InterestAdjustmentAdmin(ReadOnlyFinalizedAdminMixin, admin.ModelAdmin):
    list_display = (
        "bank_account",
        "amount",
        "adjustment_date",
        "status",
        "created_by",
    )
    list_filter = ("status", "bank_account")
    search_fields = ("reason",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = (
        "receipt_number",
        "transaction_type",
        "generated_at",
        "generated_by",
    )
    list_filter = ("transaction_type", "generated_at")
    search_fields = ("receipt_number",)
    readonly_fields = (
        "receipt_number",
        "transaction_type",
        "income_transaction",
        "expense_transaction",
        "generated_at",
        "generated_by",
        "pdf_file",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(FinancialAttachment)
class FinancialAttachmentAdmin(admin.ModelAdmin):
    list_display = (
        "attachment_type",
        "file_name",
        "uploaded_by",
        "uploaded_at",
        "related_income",
        "related_expense",
    )
    list_filter = ("attachment_type", "uploaded_at")
    search_fields = (
        "uploaded_file",
        "related_income__transaction_code",
        "related_expense__transaction_code",
    )
    readonly_fields = ("uploaded_at", "file_name")


@admin.register(BalanceSnapshot)
class BalanceSnapshotAdmin(admin.ModelAdmin):
    list_display = (
        "bank_account",
        "snapshot_date",
        "period_year",
        "period_month",
        "opening_balance",
        "closing_balance",
        "generated_by_system",
    )
    list_filter = ("generated_by_system", "bank_account")
    date_hierarchy = "snapshot_date"
    readonly_fields = (
        "bank_account",
        "snapshot_date",
        "period_year",
        "period_month",
        "opening_balance",
        "closing_balance",
        "total_income",
        "total_expense",
        "total_adjustments",
        "generated_by_system",
        "generated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(FinanceApprovalRecord)
class FinanceApprovalRecordAdmin(admin.ModelAdmin):
    list_display = (
        "approval_request",
        "expense_transaction",
        "interest_adjustment",
        "final_status",
        "resolved_at",
    )
    list_filter = ("final_status", "resolved_at")
    search_fields = (
        "approval_request__object_id",
        "expense_transaction__transaction_code",
    )
    readonly_fields = (
        "expense_transaction",
        "interest_adjustment",
        "approval_request",
        "final_status",
        "resolved_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BalanceMovement)
class BalanceMovementAdmin(admin.ModelAdmin):
    list_display = (
        "bank_account",
        "movement_type",
        "amount",
        "balance_before",
        "balance_after",
        "created_at",
        "created_by",
    )
    list_filter = ("movement_type", "bank_account", "created_at")
    search_fields = (
        "income_transaction__transaction_code",
        "expense_transaction__transaction_code",
    )
    readonly_fields = (
        "bank_account",
        "movement_type",
        "amount",
        "balance_before",
        "balance_after",
        "income_transaction",
        "expense_transaction",
        "interest_adjustment",
        "created_at",
        "created_by",
        "metadata",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(FinanceAuditLog)
class FinanceAuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "actor", "timestamp")
    list_filter = ("action", "timestamp")
    search_fields = (
        "expense_transaction__transaction_code",
        "income_transaction__transaction_code",
        "metadata",
    )
    readonly_fields = (
        "action",
        "actor",
        "timestamp",
        "bank_account",
        "income_transaction",
        "expense_transaction",
        "interest_adjustment",
        "receipt",
        "approval_request",
        "metadata",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
