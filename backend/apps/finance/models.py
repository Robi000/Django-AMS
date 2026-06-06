from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core.models import TimeStampedModel, UUIDPrimaryKeyModel
from apps.core.utils.files import finance_attachment_upload_path
from apps.core.validators import (
    validate_document_extension,
    validate_file_extension,
    validate_file_size,
    validate_safe_upload_name,
)

MONEY_ZERO = Decimal("0.00")


class FinanceTransactionType(models.TextChoices):
    """Finance category direction."""

    INCOME = "income", "Income"
    EXPENSE = "expense", "Expense"


class IncomeStatus(models.TextChoices):
    """Income transaction lifecycle states."""

    PENDING = "pending", "Pending"
    VERIFIED = "verified", "Verified"
    FINALIZED = "finalized", "Finalized"


class ExpenseStatus(models.TextChoices):
    """Expense transaction lifecycle states."""

    DRAFT = "draft", "Draft"
    PENDING_APPROVAL = "pending_approval", "Pending Approval"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    FINALIZED = "finalized", "Finalized"


class PaymentMethod(models.TextChoices):
    """Supported payment methods."""

    MANUAL_BANK_TRANSFER = "manual_bank_transfer", "Manual Bank Transfer"


class AdjustmentStatus(models.TextChoices):
    """Interest/correction adjustment lifecycle states."""

    PENDING_APPROVAL = "pending_approval", "Pending Approval"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    FINALIZED = "finalized", "Finalized"


class ReceiptTransactionType(models.TextChoices):
    """Receipt source type."""

    INCOME = "income", "Income"
    EXPENSE = "expense", "Expense"


class AttachmentType(models.TextChoices):
    """Finance attachment classifications."""

    RECEIPT = "receipt", "Receipt"
    BANK_STATEMENT = "bank_statement", "Bank Statement"
    CONTRACT = "contract", "Contract"
    TIN = "tin", "TIN"
    FS_DOCUMENT = "fs_document", "FS Document"
    OTHER = "other", "Other"


class BalanceMovementType(models.TextChoices):
    """Auditable bank balance movement direction."""

    INCOME = "income", "Income"
    EXPENSE = "expense", "Expense"
    ADJUSTMENT = "adjustment", "Adjustment"


class FinanceAuditAction(models.TextChoices):
    """Immutable finance audit event types."""

    EXPENSE_SUBMITTED = "expense_submitted", "Expense Submitted"
    APPROVAL_VOTE = "approval_vote", "Approval Vote"
    APPROVAL_APPROVED = "approval_approved", "Approval Approved"
    APPROVAL_REJECTED = "approval_rejected", "Approval Rejected"
    BALANCE_CHANGED = "balance_changed", "Balance Changed"
    RECEIPT_GENERATED = "receipt_generated", "Receipt Generated"
    TRANSACTION_FINALIZED = (
        "transaction_finalized",
        "Transaction Finalized",
    )
    FINALIZATION_BLOCKED = "finalization_blocked", "Finalization Blocked"
    INCOME_FINALIZED = "income_finalized", "Income Finalized"


class FinanceCategory(UUIDPrimaryKeyModel, TimeStampedModel):
    """Classifies income and expense transactions."""

    name = models.CharField(max_length=120, unique=True)
    transaction_type = models.CharField(
        max_length=16,
        choices=FinanceTransactionType.choices,
        db_index=True,
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["transaction_type", "name"]
        verbose_name = "finance category"
        verbose_name_plural = "finance categories"

    def __str__(self) -> str:
        return f"{self.name} ({self.transaction_type})"


class BankAccount(UUIDPrimaryKeyModel, TimeStampedModel):
    """Association bank account with service-managed balances."""

    bank_name = models.CharField(max_length=150)
    account_name = models.CharField(max_length=150)
    account_number_masked = models.CharField(max_length=64)
    currency = models.CharField(max_length=3, default="ETB")
    opening_balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=MONEY_ZERO,
    )
    current_balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=MONEY_ZERO,
    )
    available_balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=MONEY_ZERO,
    )
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["bank_name", "account_name"]
        indexes = [
            models.Index(fields=["is_active"], name="fin_bank_active_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.bank_name} - {self.account_name}"

    def clean(self) -> None:
        """Protect masked account data and non-negative balances."""
        super().clean()
        if self.current_balance < MONEY_ZERO:
            raise ValidationError(
                {"current_balance": "Current balance cannot be negative."}
            )
        if self.available_balance < MONEY_ZERO:
            raise ValidationError(
                {"available_balance": "Available balance cannot be negative."}
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Prevent manual balance changes outside BalanceService."""
        if self._state.adding:
            self.current_balance = self.opening_balance
            self.available_balance = self.opening_balance
        elif not getattr(self, "_allow_balance_update", False):
            original = (
                type(self)
                .objects.only(
                    "current_balance",
                    "available_balance",
                )
                .get(pk=self.pk)
            )
            if (
                original.current_balance != self.current_balance
                or original.available_balance != self.available_balance
            ):
                raise ValidationError(
                    "Bank balances must be updated through BalanceService."
                )
        super().save(*args, **kwargs)


class Receipt(UUIDPrimaryKeyModel):
    """Immutable proof of a finalized transaction."""

    receipt_number = models.CharField(
        max_length=32,
        unique=True,
        editable=False,
        db_index=True,
    )
    transaction_type = models.CharField(
        max_length=16,
        choices=ReceiptTransactionType.choices,
        db_index=True,
    )
    income_transaction = models.OneToOneField(
        "IncomeTransaction",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="generated_receipt",
    )
    expense_transaction = models.OneToOneField(
        "ExpenseTransaction",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="generated_receipt",
    )
    generated_at = models.DateTimeField(default=timezone.now, db_index=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generated_receipts",
    )
    pdf_file = models.FileField(
        upload_to=finance_attachment_upload_path,
        blank=True,
    )

    class Meta:
        ordering = ["-generated_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    (
                        Q(income_transaction__isnull=False)
                        & Q(expense_transaction__isnull=True)
                    )
                    | (
                        Q(income_transaction__isnull=True)
                        & Q(expense_transaction__isnull=False)
                    )
                ),
                name="finance_receipt_one_source",
            ),
        ]

    def __str__(self) -> str:
        return self.receipt_number

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and not self._state.adding:
            raise ValidationError("Receipts are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError("Receipts are immutable.")


class FinalizedImmutableMixin:
    """Protect finalized finance records from edits and deletes."""

    FINAL_STATUS = "finalized"
    IMMUTABLE_FIELDS: tuple[str, ...] = ()

    def _validate_finalized_immutability(self) -> None:
        if not self.pk or self._state.adding:
            return
        original = type(self).objects.filter(pk=self.pk).first()
        if original is None or original.status != self.FINAL_STATUS:
            return
        changed = []
        for field_name in self.IMMUTABLE_FIELDS:
            if getattr(original, field_name) != getattr(self, field_name):
                changed.append(field_name)
        if changed:
            raise ValidationError("Finalized finance records are immutable.")

    def delete(self, *args: Any, **kwargs: Any) -> None:
        if getattr(self, "status", None) == self.FINAL_STATUS:
            raise ValidationError(
                "Finalized finance records cannot be deleted."
            )
        super().delete(*args, **kwargs)


class IncomeTransaction(
    FinalizedImmutableMixin,
    UUIDPrimaryKeyModel,
    TimeStampedModel,
):
    """Money received by the association."""

    IMMUTABLE_FIELDS = (
        "transaction_code",
        "payer_name",
        "related_member_id",
        "amount",
        "category_id",
        "bank_account_id",
        "payment_date",
        "payment_method",
        "reference_number",
        "fs_number",
        "tin_number",
        "status",
        "finalized_at",
        "finalized_by_id",
    )

    transaction_code = models.CharField(
        max_length=32,
        unique=True,
        editable=False,
        db_index=True,
    )
    payer_name = models.CharField(max_length=255)
    related_member = models.ForeignKey(
        "members.Member",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="income_transactions",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    category = models.ForeignKey(
        FinanceCategory,
        on_delete=models.PROTECT,
        related_name="income_transactions",
    )
    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name="income_transactions",
    )
    payment_date = models.DateField(default=timezone.localdate, db_index=True)
    payment_method = models.CharField(
        max_length=32,
        choices=PaymentMethod.choices,
        default=PaymentMethod.MANUAL_BANK_TRANSFER,
    )
    reference_number = models.CharField(max_length=120, blank=True)
    fs_number = models.CharField(max_length=120, blank=True)
    tin_number = models.CharField(max_length=120, blank=True)
    receipt = models.OneToOneField(
        Receipt,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="income_receipt_link",
    )
    status = models.CharField(
        max_length=16,
        choices=IncomeStatus.choices,
        default=IncomeStatus.PENDING,
        db_index=True,
    )
    finalized_at = models.DateTimeField(null=True, blank=True, db_index=True)
    finalized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="finalized_income_transactions",
    )

    class Meta:
        ordering = ["-payment_date", "-created_at"]
        indexes = [
            models.Index(fields=["status"], name="fin_income_status_idx"),
            models.Index(
                fields=["bank_account", "status"],
                name="fin_income_bank_idx",
            ),
            models.Index(
                fields=["category", "payment_date"],
                name="fin_income_category_idx",
            ),
        ]

    def __str__(self) -> str:
        return self.transaction_code

    def clean(self) -> None:
        super().clean()
        if self.amount <= MONEY_ZERO:
            raise ValidationError(
                {"amount": "Income amount must be positive."}
            )
        if (
            self.category_id
            and self.category.transaction_type != FinanceTransactionType.INCOME
        ):
            raise ValidationError(
                {"category": "Income must use an income category."}
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        self._validate_finalized_immutability()
        super().save(*args, **kwargs)


class ExpenseTransaction(
    FinalizedImmutableMixin,
    UUIDPrimaryKeyModel,
    TimeStampedModel,
):
    """Governance-approved money leaving the association."""

    IMMUTABLE_FIELDS = (
        "transaction_code",
        "receiver_name",
        "amount",
        "category_id",
        "bank_from_id",
        "receiver_bank_details",
        "contract_number",
        "approval_document_number",
        "reason",
        "available_balance_at_request",
        "status",
        "finalized_at",
        "finalized_by_id",
    )

    transaction_code = models.CharField(
        max_length=32,
        unique=True,
        editable=False,
        db_index=True,
    )
    receiver_name = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    category = models.ForeignKey(
        FinanceCategory,
        on_delete=models.PROTECT,
        related_name="expense_transactions",
    )
    bank_from = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name="expense_transactions",
    )
    receiver_bank_details = models.TextField(blank=True)
    contract_number = models.CharField(max_length=120, blank=True)
    approval_document_number = models.CharField(max_length=120, blank=True)
    reason = models.TextField()
    available_balance_at_request = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=MONEY_ZERO,
    )
    status = models.CharField(
        max_length=24,
        choices=ExpenseStatus.choices,
        default=ExpenseStatus.DRAFT,
        db_index=True,
    )
    finalized_at = models.DateTimeField(null=True, blank=True, db_index=True)
    finalized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="finalized_expense_transactions",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"], name="fin_expense_status_idx"),
            models.Index(
                fields=["bank_from", "status"],
                name="fin_expense_bank_idx",
            ),
            models.Index(fields=["category"], name="fin_exp_category_idx"),
        ]

    def __str__(self) -> str:
        return self.transaction_code

    def clean(self) -> None:
        super().clean()
        if self.amount <= MONEY_ZERO:
            raise ValidationError(
                {"amount": "Expense amount must be positive."}
            )
        if (
            self.category_id
            and self.category.transaction_type
            != FinanceTransactionType.EXPENSE
        ):
            raise ValidationError(
                {"category": "Expense must use an expense category."}
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        self._validate_finalized_immutability()
        super().save(*args, **kwargs)


class InterestAdjustment(
    FinalizedImmutableMixin,
    UUIDPrimaryKeyModel,
    TimeStampedModel,
):
    """Bank interest or correction entry."""

    IMMUTABLE_FIELDS = (
        "bank_account_id",
        "amount",
        "adjustment_date",
        "reason",
        "supporting_statement",
        "created_by_id",
        "status",
    )

    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name="interest_adjustments",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    adjustment_date = models.DateField(
        default=timezone.localdate,
        db_index=True,
    )
    reason = models.TextField()
    supporting_statement = models.FileField(
        upload_to=finance_attachment_upload_path,
        blank=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_interest_adjustments",
    )
    status = models.CharField(
        max_length=24,
        choices=AdjustmentStatus.choices,
        default=AdjustmentStatus.PENDING_APPROVAL,
        db_index=True,
    )

    class Meta:
        ordering = ["-adjustment_date", "-created_at"]

    def __str__(self) -> str:
        return f"{self.bank_account} {self.amount}"

    def clean(self) -> None:
        super().clean()
        if self.amount == MONEY_ZERO:
            raise ValidationError(
                {"amount": "Adjustment amount cannot be zero."}
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        self._validate_finalized_immutability()
        super().save(*args, **kwargs)


class FinancialAttachment(UUIDPrimaryKeyModel):
    """Supporting private finance file."""

    attachment_type = models.CharField(
        max_length=24,
        choices=AttachmentType.choices,
        default=AttachmentType.OTHER,
        db_index=True,
    )
    uploaded_file = models.FileField(
        upload_to=finance_attachment_upload_path,
        validators=[
            validate_file_size,
            validate_safe_upload_name,
            validate_file_extension,
            validate_document_extension,
        ],
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="finance_attachments",
    )
    uploaded_at = models.DateTimeField(default=timezone.now, db_index=True)
    related_income = models.ForeignKey(
        IncomeTransaction,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="attachments",
    )
    related_expense = models.ForeignKey(
        ExpenseTransaction,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="attachments",
    )

    class Meta:
        ordering = ["-uploaded_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(related_income__isnull=False)
                    | Q(related_expense__isnull=False)
                ),
                name="finance_attachment_has_parent",
            ),
        ]

    @property
    def file_name(self) -> str:
        return self.uploaded_file.name.rsplit("/", 1)[-1]


class BalanceSnapshot(UUIDPrimaryKeyModel):
    """Immutable monthly balance checkpoint."""

    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name="balance_snapshots",
    )
    snapshot_date = models.DateField(db_index=True)
    period_year = models.PositiveSmallIntegerField(default=0, db_index=True)
    period_month = models.PositiveSmallIntegerField(default=0, db_index=True)
    opening_balance = models.DecimalField(max_digits=14, decimal_places=2)
    closing_balance = models.DecimalField(max_digits=14, decimal_places=2)
    total_income = models.DecimalField(max_digits=14, decimal_places=2)
    total_expense = models.DecimalField(max_digits=14, decimal_places=2)
    total_adjustments = models.DecimalField(max_digits=14, decimal_places=2)
    generated_by_system = models.BooleanField(default=True, db_index=True)
    generated_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-snapshot_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["bank_account", "snapshot_date"],
                name="finance_snapshot_bank_date_uniq",
            ),
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and not self._state.adding:
            raise ValidationError("Balance snapshots are immutable.")
        self.period_year = self.snapshot_date.year
        self.period_month = self.snapshot_date.month
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError("Balance snapshots are immutable.")


class FinanceApprovalRecord(UUIDPrimaryKeyModel):
    """Links finance records to the generic approval engine."""

    expense_transaction = models.ForeignKey(
        ExpenseTransaction,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approval_records",
    )
    interest_adjustment = models.ForeignKey(
        InterestAdjustment,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approval_records",
    )
    approval_request = models.ForeignKey(
        "approvals.ApprovalRequest",
        on_delete=models.PROTECT,
        related_name="finance_records",
    )
    final_status = models.CharField(
        max_length=24,
        choices=ExpenseStatus.choices,
        default=ExpenseStatus.PENDING_APPROVAL,
        db_index=True,
    )
    resolved_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-resolved_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["approval_request"],
                name="finance_approval_request_uniq",
            ),
            models.CheckConstraint(
                condition=(
                    (
                        Q(expense_transaction__isnull=False)
                        & Q(interest_adjustment__isnull=True)
                    )
                    | (
                        Q(expense_transaction__isnull=True)
                        & Q(interest_adjustment__isnull=False)
                    )
                ),
                name="finance_approval_one_target",
            ),
        ]

    def __str__(self) -> str:
        return str(self.approval_request_id)

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and not self._state.adding:
            original = type(self).objects.filter(pk=self.pk).first()
            if original is not None and original.resolved_at is not None:
                raise ValidationError(
                    "Resolved finance approval records are immutable."
                )
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError("Finance approval records are immutable.")


class BalanceMovement(UUIDPrimaryKeyModel):
    """Immutable audit record for bank balance mutations."""

    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name="balance_movements",
    )
    movement_type = models.CharField(
        max_length=16,
        choices=BalanceMovementType.choices,
        db_index=True,
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    balance_before = models.DecimalField(max_digits=14, decimal_places=2)
    balance_after = models.DecimalField(max_digits=14, decimal_places=2)
    income_transaction = models.ForeignKey(
        IncomeTransaction,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="balance_movements",
    )
    expense_transaction = models.ForeignKey(
        ExpenseTransaction,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="balance_movements",
    )
    interest_adjustment = models.ForeignKey(
        InterestAdjustment,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="balance_movements",
    )
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="finance_balance_movements",
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["bank_account", "created_at"],
                name="fin_move_bank_time_idx",
            ),
            models.Index(
                fields=["movement_type", "created_at"],
                name="fin_move_type_time_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    (
                        Q(income_transaction__isnull=False)
                        & Q(expense_transaction__isnull=True)
                        & Q(interest_adjustment__isnull=True)
                    )
                    | (
                        Q(income_transaction__isnull=True)
                        & Q(expense_transaction__isnull=False)
                        & Q(interest_adjustment__isnull=True)
                    )
                    | (
                        Q(income_transaction__isnull=True)
                        & Q(expense_transaction__isnull=True)
                        & Q(interest_adjustment__isnull=False)
                    )
                ),
                name="finance_movement_one_source",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.movement_type} {self.amount} on {self.bank_account}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and not self._state.adding:
            raise ValidationError("Balance movements are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError("Balance movements are immutable.")


class FinanceAuditLog(UUIDPrimaryKeyModel):
    """Append-only finance governance audit event."""

    action = models.CharField(
        max_length=32,
        choices=FinanceAuditAction.choices,
        db_index=True,
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="finance_audit_events",
    )
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_events",
    )
    income_transaction = models.ForeignKey(
        IncomeTransaction,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_events",
    )
    expense_transaction = models.ForeignKey(
        ExpenseTransaction,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_events",
    )
    interest_adjustment = models.ForeignKey(
        InterestAdjustment,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_events",
    )
    receipt = models.ForeignKey(
        Receipt,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_events",
    )
    approval_request = models.ForeignKey(
        "approvals.ApprovalRequest",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="finance_audit_events",
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(
                fields=["action", "timestamp"],
                name="fin_audit_action_time_idx",
            ),
            models.Index(
                fields=["actor", "timestamp"],
                name="fin_audit_actor_time_idx",
            ),
            models.Index(
                fields=["expense_transaction", "timestamp"],
                name="fin_audit_exp_time_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.action} at {self.timestamp.isoformat()}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and not self._state.adding:
            raise ValidationError("Finance audit logs are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError("Finance audit logs are immutable.")
