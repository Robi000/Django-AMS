from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.finance.models import (
    FinanceCategory,
    IncomeStatus,
    IncomeTransaction,
    PaymentMethod,
)

from .balance_engine_service import BalanceEngineService
from .governance_validation_service import GovernanceValidationService
from .transaction_finalization_service import TransactionFinalizationService


class IncomeService:
    """Income transaction lifecycle service."""

    @staticmethod
    def _require_finance(user) -> None:
        GovernanceValidationService.require_finance_manager(user)

    @staticmethod
    def _next_income_code() -> str:
        year = timezone.localdate().year
        prefix = f"INC-{year}-"
        last_code = (
            IncomeTransaction.objects.select_for_update()
            .filter(transaction_code__startswith=prefix)
            .order_by("-transaction_code")
            .values_list("transaction_code", flat=True)
            .first()
        )
        sequence = int(last_code.rsplit("-", 1)[1]) + 1 if last_code else 1
        while True:
            code = f"{prefix}{sequence:04d}"
            if not IncomeTransaction.objects.filter(
                transaction_code=code
            ).exists():
                return code
            sequence += 1

    @classmethod
    @transaction.atomic
    def create_income(
        cls,
        *,
        actor,
        payer_name: str,
        amount,
        category: FinanceCategory,
        bank_account,
        related_member=None,
        payment_date=None,
        payment_method: str = PaymentMethod.MANUAL_BANK_TRANSFER,
        reference_number: str = "",
        fs_number: str = "",
        tin_number: str = "",
        status: str = IncomeStatus.PENDING,
    ) -> IncomeTransaction:
        """Create an income transaction without mutating balances."""
        cls._require_finance(actor)
        income = IncomeTransaction.objects.create(
            transaction_code=cls._next_income_code(),
            payer_name=payer_name,
            related_member=related_member,
            amount=BalanceEngineService.quantize(amount),
            category=category,
            bank_account=bank_account,
            payment_date=payment_date or timezone.localdate(),
            payment_method=payment_method,
            reference_number=reference_number,
            fs_number=fs_number,
            tin_number=tin_number,
            status=status,
        )
        income.full_clean()
        return income

    @classmethod
    @transaction.atomic
    def verify_income(
        cls, *, income: IncomeTransaction, actor
    ) -> IncomeTransaction:
        """Mark an income transaction verified before finalization."""
        cls._require_finance(actor)
        if income.status != IncomeStatus.PENDING:
            return income
        income.status = IncomeStatus.VERIFIED
        income.save(update_fields=["status", "updated_at"])
        return income

    @classmethod
    def finalize_income(
        cls,
        *,
        income: IncomeTransaction,
        actor,
    ) -> IncomeTransaction:
        """Finalize income through the authorized finalization service."""
        cls._require_finance(actor)
        return TransactionFinalizationService.finalize_income(
            income=income,
            actor=actor,
        )
