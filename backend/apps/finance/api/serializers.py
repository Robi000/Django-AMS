from __future__ import annotations

from decimal import Decimal

from rest_framework import serializers

from apps.accounts.api.serializers import UserSummarySerializer
from apps.approvals.models import ApprovalRequest, ApprovalVote
from apps.finance.models import (
    BalanceMovement,
    BalanceSnapshot,
    BankAccount,
    ExpenseTransaction,
    FinanceAuditLog,
    FinanceCategory,
    FinanceTransactionType,
    FinancialAttachment,
    IncomeTransaction,
    InterestAdjustment,
    Receipt,
)
from apps.finance.services.balance_service import BalanceService
from apps.members.models import Member


class FinanceCategorySerializer(serializers.ModelSerializer):
    """Finance category representation."""

    class Meta:
        model = FinanceCategory
        fields = (
            "id",
            "name",
            "transaction_type",
            "description",
            "is_active",
        )


class BankAccountSerializer(serializers.ModelSerializer):
    """Bank account representation with service-managed balances readonly."""

    class Meta:
        model = BankAccount
        fields = (
            "id",
            "bank_name",
            "account_name",
            "account_number_masked",
            "currency",
            "opening_balance",
            "current_balance",
            "available_balance",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "current_balance",
            "available_balance",
            "created_at",
            "updated_at",
        )


class ReceiptSerializer(serializers.ModelSerializer):
    """Immutable receipt metadata without raw file URL exposure."""

    generated_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = Receipt
        fields = (
            "id",
            "receipt_number",
            "transaction_type",
            "income_transaction",
            "expense_transaction",
            "generated_at",
            "generated_by",
        )
        read_only_fields = fields


class IncomeTransactionSerializer(serializers.ModelSerializer):
    """Income transaction serializer."""

    finalized_by = UserSummarySerializer(read_only=True)
    receipt = ReceiptSerializer(read_only=True)

    class Meta:
        model = IncomeTransaction
        fields = (
            "id",
            "transaction_code",
            "payer_name",
            "related_member",
            "amount",
            "category",
            "bank_account",
            "payment_date",
            "payment_method",
            "reference_number",
            "fs_number",
            "tin_number",
            "receipt",
            "status",
            "finalized_at",
            "finalized_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "transaction_code",
            "receipt",
            "status",
            "finalized_at",
            "finalized_by",
            "created_at",
            "updated_at",
        )

    def validate_amount(self, value: Decimal) -> Decimal:
        """Normalize and validate money precision."""
        amount = BalanceService.quantize(value)
        if amount <= Decimal("0.00"):
            raise serializers.ValidationError("Amount must be positive.")
        return amount

    def validate_category(self, value: FinanceCategory) -> FinanceCategory:
        """Ensure income records use an income category."""
        if value.transaction_type != FinanceTransactionType.INCOME:
            raise serializers.ValidationError(
                "Income must use an income category."
            )
        return value

    def validate(self, attrs):
        """Block API edits after finalization."""
        if self.instance and self.instance.status == "finalized":
            raise serializers.ValidationError(
                "Finalized income transactions are immutable."
            )
        return attrs


class ExpenseTransactionSerializer(serializers.ModelSerializer):
    """Expense transaction serializer."""

    finalized_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = ExpenseTransaction
        fields = (
            "id",
            "transaction_code",
            "receiver_name",
            "amount",
            "category",
            "bank_from",
            "receiver_bank_details",
            "contract_number",
            "approval_document_number",
            "reason",
            "available_balance_at_request",
            "status",
            "finalized_at",
            "finalized_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "transaction_code",
            "available_balance_at_request",
            "status",
            "finalized_at",
            "finalized_by",
            "created_at",
            "updated_at",
        )

    def validate_amount(self, value: Decimal) -> Decimal:
        """Normalize and validate money precision."""
        amount = BalanceService.quantize(value)
        if amount <= Decimal("0.00"):
            raise serializers.ValidationError("Amount must be positive.")
        return amount

    def validate_category(self, value: FinanceCategory) -> FinanceCategory:
        """Ensure expense records use an expense category."""
        if value.transaction_type != FinanceTransactionType.EXPENSE:
            raise serializers.ValidationError(
                "Expense must use an expense category."
            )
        return value

    def validate(self, attrs):
        """Block API edits after terminal workflow states."""
        if self.instance and self.instance.status in {"finalized", "rejected"}:
            raise serializers.ValidationError(
                "Finalized or rejected expenses cannot be edited."
            )
        return attrs


class InterestAdjustmentSerializer(serializers.ModelSerializer):
    """Interest or correction adjustment serializer."""

    created_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = InterestAdjustment
        fields = (
            "id",
            "bank_account",
            "amount",
            "adjustment_date",
            "reason",
            "created_by",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "created_by",
            "status",
            "created_at",
            "updated_at",
        )

    def validate_amount(self, value: Decimal) -> Decimal:
        """Normalize adjustment amount."""
        amount = BalanceService.quantize(value)
        if amount == Decimal("0.00"):
            raise serializers.ValidationError("Adjustment cannot be zero.")
        return amount


class FinancialAttachmentSerializer(serializers.ModelSerializer):
    """Private finance attachment metadata and upload payload."""

    uploaded_by = UserSummarySerializer(read_only=True)
    file_name = serializers.CharField(read_only=True)
    uploaded_file = serializers.FileField(write_only=True)

    class Meta:
        model = FinancialAttachment
        fields = (
            "id",
            "attachment_type",
            "uploaded_file",
            "file_name",
            "uploaded_by",
            "uploaded_at",
            "related_income",
            "related_expense",
        )
        read_only_fields = ("id", "file_name", "uploaded_by", "uploaded_at")

    def validate(self, attrs):
        """Ensure an attachment belongs to exactly one finance record."""
        related_income = attrs.get("related_income")
        related_expense = attrs.get("related_expense")
        if bool(related_income) == bool(related_expense):
            raise serializers.ValidationError(
                "Attach the file to exactly one income or expense."
            )
        return attrs


class BalanceSnapshotSerializer(serializers.ModelSerializer):
    """Immutable monthly balance checkpoint serializer."""

    class Meta:
        model = BalanceSnapshot
        fields = (
            "id",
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
        read_only_fields = fields


class BalanceSnapshotGenerateSerializer(serializers.Serializer):
    """Payload for generating a monthly balance snapshot."""

    bank_account = serializers.PrimaryKeyRelatedField(
        queryset=BankAccount.objects.filter(is_active=True),
    )
    snapshot_date = serializers.DateField()


class BalanceMovementSerializer(serializers.ModelSerializer):
    """Immutable balance movement representation."""

    created_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = BalanceMovement
        fields = (
            "id",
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
        read_only_fields = fields


class FinanceAuditLogSerializer(serializers.ModelSerializer):
    """Read-only immutable finance audit event serializer."""

    actor = UserSummarySerializer(read_only=True)

    class Meta:
        model = FinanceAuditLog
        fields = (
            "id",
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
        read_only_fields = fields


class FinancePendingApprovalSerializer(serializers.ModelSerializer):
    """Pending finance approval queue item."""

    transaction_code = serializers.SerializerMethodField()
    amount = serializers.SerializerMethodField()
    status = serializers.CharField()

    class Meta:
        model = ApprovalRequest
        fields = (
            "id",
            "action_type",
            "status",
            "transaction_code",
            "amount",
            "created_at",
        )

    def get_transaction_code(self, obj) -> str:
        target = obj.content_object
        return getattr(target, "transaction_code", "")

    def get_amount(self, obj) -> str:
        target = obj.content_object
        amount = getattr(target, "amount", None)
        return str(amount) if amount is not None else ""


class FinanceVoteSerializer(serializers.Serializer):
    """Payload for finance approval voting."""

    approval_request = serializers.PrimaryKeyRelatedField(
        queryset=ApprovalRequest.objects.all()
    )
    decision = serializers.ChoiceField(choices=ApprovalVote.Decision.choices)
    comments = serializers.CharField(required=False, allow_blank=True)


class BalanceSummaryQuerySerializer(serializers.Serializer):
    """Optional query payload for balance summaries."""

    bank_account = serializers.PrimaryKeyRelatedField(
        queryset=BankAccount.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)


class MonthlySummaryQuerySerializer(serializers.Serializer):
    """Monthly summary request query/payload."""

    bank_account = serializers.PrimaryKeyRelatedField(
        queryset=BankAccount.objects.filter(is_active=True),
    )
    year = serializers.IntegerField(min_value=2000, max_value=9999)
    month = serializers.IntegerField(min_value=1, max_value=12)


class MonthlyClosingSerializer(MonthlySummaryQuerySerializer):
    """Monthly close request payload."""

    pass


class ReconciliationQuerySerializer(serializers.Serializer):
    """Reconciliation request query."""

    snapshot = serializers.PrimaryKeyRelatedField(
        queryset=BalanceSnapshot.objects.select_related("bank_account"),
    )


class FinanceExportQuerySerializer(serializers.Serializer):
    """Common export query parameters."""

    export_type = serializers.ChoiceField(
        choices=(
            ("income", "Income"),
            ("expenses", "Expenses"),
            ("monthly_summary", "Monthly Summary"),
            ("reconciliation", "Reconciliation"),
            ("membership_payments", "Membership Payments"),
        )
    )
    bank_account = serializers.PrimaryKeyRelatedField(
        queryset=BankAccount.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    snapshot = serializers.PrimaryKeyRelatedField(
        queryset=BalanceSnapshot.objects.select_related("bank_account"),
        required=False,
        allow_null=True,
    )
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)

    def validate(self, attrs):
        """Validate export-specific requirements."""
        export_type = attrs["export_type"]
        if export_type == "monthly_summary" and not attrs.get("bank_account"):
            raise serializers.ValidationError(
                "bank_account is required for monthly summary export."
            )
        if export_type == "reconciliation" and not attrs.get("snapshot"):
            raise serializers.ValidationError(
                "snapshot is required for reconciliation export."
            )
        date_required = {
            "income",
            "expenses",
            "monthly_summary",
            "membership_payments",
        }
        if export_type in date_required and (
            not attrs.get("start_date") or not attrs.get("end_date")
        ):
            raise serializers.ValidationError(
                "start_date and end_date are required for this export."
            )
        return attrs


class FinanceMemberField(serializers.PrimaryKeyRelatedField):
    """Member relation field with optimized queryset."""

    def get_queryset(self):
        return Member.objects.select_related("user", "membership_type")
