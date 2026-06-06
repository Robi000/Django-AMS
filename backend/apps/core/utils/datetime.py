from __future__ import annotations

from datetime import datetime, timedelta

from django.utils import timezone


def current_local_time() -> datetime:
    """Return the current timezone-aware datetime in the active timezone."""
    return timezone.localtime(timezone.now())


def expiry_date_from_days(
    days: int, start: datetime | None = None
) -> datetime:
    """Return a timezone-aware expiry datetime after a day offset."""
    base = start or current_local_time()
    if timezone.is_naive(base):
        base = timezone.make_aware(base, timezone.get_current_timezone())
    return timezone.localtime(base) + timedelta(days=days)


def beginning_of_month(value: datetime | None = None) -> datetime:
    """Return the first instant of the month for a timezone-aware value."""
    base = timezone.localtime(value or timezone.now())
    return base.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def end_of_month(value: datetime | None = None) -> datetime:
    """Return the final representable instant of the month."""
    start = beginning_of_month(value)
    if start.month == 12:
        next_month = start.replace(year=start.year + 1, month=1)
    else:
        next_month = start.replace(month=start.month + 1)
    return next_month - timedelta(microseconds=1)
