from __future__ import annotations

from typing import Any

from apps.accounts.models import CommitteeProfile
from apps.core.utils.permissions import is_super_admin

FINANCE_POSITIONS = {
    CommitteeProfile.Position.PRESIDENT,
    CommitteeProfile.Position.FINANCE,
    CommitteeProfile.Position.ACCOUNTANT,
}


def active_finance_profile(user: Any) -> CommitteeProfile | None:
    """Return active finance-authorized committee profile when present."""
    if not getattr(user, "is_authenticated", False):
        return None
    return CommitteeProfile.objects.filter(
        user=user,
        is_active=True,
        position__in=FINANCE_POSITIONS,
    ).first()


def can_manage_finance(user: Any) -> bool:
    """Return whether a user can manage finance records."""
    return is_super_admin(user) or active_finance_profile(user) is not None
