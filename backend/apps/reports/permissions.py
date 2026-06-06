from __future__ import annotations

from typing import Any

from rest_framework.permissions import BasePermission

from apps.accounts.models import CommitteeProfile
from apps.core.utils.permissions import is_committee_member, is_super_admin

EXECUTIVE_POSITIONS = {
    CommitteeProfile.Position.PRESIDENT,
    CommitteeProfile.Position.DEPUTY_PRESIDENT,
    CommitteeProfile.Position.SECRETARY,
    CommitteeProfile.Position.FINANCE,
    CommitteeProfile.Position.ACCOUNTANT,
}

FINANCE_REPORT_POSITIONS = {
    CommitteeProfile.Position.PRESIDENT,
    CommitteeProfile.Position.FINANCE,
    CommitteeProfile.Position.ACCOUNTANT,
}


def get_active_committee_position(user: Any) -> str:
    """Return the active committee position for a user, if present."""
    if not getattr(user, "is_authenticated", False):
        return ""

    profile = getattr(user, "committee_profile", None)
    if profile is None or not getattr(profile, "is_active", False):
        return ""
    return str(getattr(profile, "position", ""))


def has_committee_report_access(user: Any) -> bool:
    """Return whether a user may access committee-level reports."""
    if is_super_admin(user):
        return True
    if not is_committee_member(user):
        return False
    return get_active_committee_position(user) in EXECUTIVE_POSITIONS


def has_finance_report_access(user: Any) -> bool:
    """Return whether a user may access finance-sensitive reports."""
    if is_super_admin(user):
        return True
    if not is_committee_member(user):
        return False
    return get_active_committee_position(user) in FINANCE_REPORT_POSITIONS


class IsCommitteeReporter(BasePermission):
    """Allow active committee users and super admins."""

    message = "Committee governance access is required."

    def has_permission(self, request, view) -> bool:
        return has_committee_report_access(request.user)


class IsFinanceReporter(BasePermission):
    """Allow finance governance users and super admins."""

    message = "Finance reporting access is required."

    def has_permission(self, request, view) -> bool:
        return has_finance_report_access(request.user)
