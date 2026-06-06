from __future__ import annotations


class FinanceError(Exception):
    """Base exception for finance domain errors."""


class InsufficientBalance(FinanceError):
    """Raised when an expense would overdraw a bank account."""


class FinanceBalanceError(InsufficientBalance):
    """Raised when a guarded balance operation cannot be completed."""


class FinalizedRecordImmutable(FinanceError):
    """Raised when a finalized finance record is modified."""


class FinanceGovernanceError(FinanceError):
    """Raised when finance governance rules are violated."""
