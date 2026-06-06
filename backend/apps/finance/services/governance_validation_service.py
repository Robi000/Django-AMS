from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.core.exceptions import PermissionDenied, ValidationError

from apps.accounts.models import CommitteeProfile, User
from apps.core.utils.permissions import is_super_admin
from apps.finance.exceptions import FinanceGovernanceError
from apps.finance.models import (
    AdjustmentStatus,
    ExpenseStatus,
    ExpenseTransaction,
    IncomeStatus,
    IncomeTransaction,
    InterestAdjustment,
)
from apps.finance.permissions import FINANCE_POSITIONS, can_manage_finance


class GovernanceValidationService:
    """Central finance governance and lifecycle validation service."""

    REQUIRED_FINANCE_POSITIONS = {
        CommitteeProfile.Position.PRESIDENT,
        CommitteeProfile.Position.FINANCE,
        CommitteeProfile.Position.ACCOUNTANT,
    }

    @classmethod
    def require_finance_manager(cls, user: Any) -> None:
        """Require an active finance-governance actor."""
        if not can_manage_finance(user):
            raise PermissionDenied("Finance governance permission required.")

    @classmethod
    def validate_finance_voter(cls, user: Any) -> str:
        """Validate that a user may vote on finance approvals."""
        if is_super_admin(user):
            return "super_admin"

        if not getattr(user, "is_authenticated", False):
            raise PermissionDenied("Authentication is required.")

        profile = (
            CommitteeProfile.objects.filter(
                user=user,
                is_active=True,
                position__in=FINANCE_POSITIONS,
            )
            .only("position")
            .first()
        )
        if profile is None:
            raise PermissionDenied(
                "Only required finance committee positions may vote."
            )
        return profile.position

    @classmethod
    def validate_finance_approvers(cls) -> None:
        """Ensure required finance governance positions are configured."""
        active_positions = set(
            CommitteeProfile.objects.filter(
                is_active=True,
                position__in=cls.REQUIRED_FINANCE_POSITIONS,
            ).values_list("position", flat=True)
        )
        missing = cls.REQUIRED_FINANCE_POSITIONS - active_positions
        president_missing = CommitteeProfile.Position.PRESIDENT in missing
        super_admin_exists = User.objects.filter(
            is_active=True,
            is_superuser=True,
        ).exists()
        if president_missing and super_admin_exists:
            missing.remove(CommitteeProfile.Position.PRESIDENT)

        if missing:
            labels = ", ".join(sorted(missing))
            raise FinanceGovernanceError(
                f"Missing active finance approver positions: {labels}."
            )

    @staticmethod
    def validate_income_finalizable(income: IncomeTransaction) -> None:
        """Block invalid income finalization attempts."""
        if income.status == IncomeStatus.FINALIZED:
            raise ValidationError("Income is already finalized.")
        if income.amount <= Decimal("0.00"):
            raise ValidationError("Income amount must be positive.")

    @staticmethod
    def validate_expense_submittable(expense: ExpenseTransaction) -> None:
        """Validate that an expense can enter approval workflow."""
        if expense.status in {
            ExpenseStatus.PENDING_APPROVAL,
            ExpenseStatus.APPROVED,
            ExpenseStatus.FINALIZED,
            ExpenseStatus.REJECTED,
        }:
            raise ValidationError(
                "Only draft expenses can be submitted for approval."
            )
        if expense.amount <= Decimal("0.00"):
            raise ValidationError("Expense amount must be positive.")

    @staticmethod
    def validate_expense_finalizable(expense: ExpenseTransaction) -> None:
        """Validate that an expense can be finalized."""
        if expense.status == ExpenseStatus.FINALIZED:
            raise ValidationError("Expense is already finalized.")
        if expense.status == ExpenseStatus.REJECTED:
            raise ValidationError("Rejected expenses cannot be finalized.")
        if expense.status != ExpenseStatus.APPROVED:
            raise ValidationError(
                "Expense must be approved before finalizing."
            )

    @staticmethod
    def validate_adjustment_finalizable(
        adjustment: InterestAdjustment,
    ) -> None:
        """Validate that an interest adjustment can be finalized."""
        if adjustment.status == AdjustmentStatus.FINALIZED:
            raise ValidationError("Adjustment is already finalized.")
        if adjustment.status == AdjustmentStatus.REJECTED:
            raise ValidationError("Rejected adjustments cannot be finalized.")
        if adjustment.status != AdjustmentStatus.APPROVED:
            raise ValidationError(
                "Adjustment must be approved before finalizing."
            )
