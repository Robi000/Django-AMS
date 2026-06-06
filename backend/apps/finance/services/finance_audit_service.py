from __future__ import annotations

from typing import Any

from apps.finance.models import FinanceAuditAction, FinanceAuditLog


class FinanceAuditService:
    """Append-only finance audit event writer."""

    @staticmethod
    def log_event(
        *,
        action: str,
        actor=None,
        bank_account=None,
        income_transaction=None,
        expense_transaction=None,
        interest_adjustment=None,
        receipt=None,
        approval_request=None,
        metadata: dict[str, Any] | None = None,
    ) -> FinanceAuditLog:
        """Persist an immutable finance governance audit event."""
        return FinanceAuditLog.objects.create(
            action=action,
            actor=actor,
            bank_account=bank_account,
            income_transaction=income_transaction,
            expense_transaction=expense_transaction,
            interest_adjustment=interest_adjustment,
            receipt=receipt,
            approval_request=approval_request,
            metadata=metadata or {},
        )

    @classmethod
    def log_finalization_blocked(
        cls,
        *,
        actor=None,
        expense_transaction=None,
        interest_adjustment=None,
        bank_account=None,
        reason: str,
    ) -> FinanceAuditLog:
        """Record a failed finalization attempt for governance review."""
        return cls.log_event(
            action=FinanceAuditAction.FINALIZATION_BLOCKED,
            actor=actor,
            bank_account=bank_account,
            expense_transaction=expense_transaction,
            interest_adjustment=interest_adjustment,
            metadata={"reason": reason},
        )
