from __future__ import annotations

import secrets
from datetime import date, datetime

from django.utils import timezone


def _local_date(value: date | datetime | None = None) -> date:
    """Normalize a date or datetime to the active local date."""
    if value is None:
        return timezone.localdate()
    if isinstance(value, datetime):
        if timezone.is_naive(value):
            value = timezone.make_aware(
                value,
                timezone.get_current_timezone(),
            )
        return timezone.localtime(value).date()
    return value


def _sequence_or_token(sequence: int | None, width: int = 6) -> str:
    """Return a fixed-width sequence or random uppercase token."""
    if sequence is not None:
        return f"{sequence:0{width}d}"
    return secrets.token_hex(3).upper()


def generate_member_number(
    sequence: int | None = None,
    when: date | datetime | None = None,
) -> str:
    """Generate a member number such as MEM-20260516-000001."""
    value = _local_date(when)
    return f"MEM-{value:%Y%m%d}-{_sequence_or_token(sequence)}"


def generate_receipt_number(
    sequence: int | None = None,
    when: date | datetime | None = None,
) -> str:
    """Generate a receipt number such as RCP-202605-000001."""
    value = _local_date(when)
    return f"RCP-{value:%Y%m}-{_sequence_or_token(sequence)}"


def generate_certificate_number(
    sequence: int | None = None,
    when: date | datetime | None = None,
) -> str:
    """Generate a certificate number such as CERT-2026-000001."""
    value = _local_date(when)
    return f"CERT-{value:%Y}-{_sequence_or_token(sequence)}"


def generate_document_number(
    sequence: int | None = None,
    when: date | datetime | None = None,
) -> str:
    """Generate a document number such as DOC-20260516-000001."""
    value = _local_date(when)
    return f"DOC-{value:%Y%m%d}-{_sequence_or_token(sequence)}"
