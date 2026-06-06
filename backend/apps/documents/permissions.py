from __future__ import annotations

from typing import Any

from apps.accounts.models import CommitteeProfile
from apps.core.choices import MembershipStatus
from apps.core.utils.permissions import is_super_admin

from .models import Document, DocumentVisibilityLevel


def active_committee_profile(user: Any) -> CommitteeProfile | None:
    """Return the user's active committee profile when present."""
    if not getattr(user, "is_authenticated", False):
        return None
    return CommitteeProfile.objects.filter(user=user, is_active=True).first()


def can_manage_documents(user: Any) -> bool:
    """Return whether a user may manage governance documents."""
    return is_super_admin(user) or active_committee_profile(user) is not None


def active_member(user: Any):
    """Return an active member profile when the user has one."""
    if not getattr(user, "is_authenticated", False):
        return None

    member = getattr(user, "member", None)
    if member is None:
        return None
    if getattr(member, "is_deleted", False):
        return None
    if member.status != MembershipStatus.ACTIVE:
        return None
    return member


def _committee_position_allowed(user: Any, positions: list[str]) -> bool:
    """Return whether the user holds one of the configured positions."""
    if is_super_admin(user):
        return True
    profile = active_committee_profile(user)
    if profile is None:
        return False
    if not positions:
        return True
    return profile.position in {str(position) for position in positions}


def can_user_access_document(user: Any, document: Document) -> bool:
    """Evaluate document access against deletion state and access rules."""
    if document.is_deleted:
        return False
    if is_super_admin(user):
        return True

    rule = getattr(document, "access_rule", None)
    if rule is None:
        return can_manage_documents(user)

    visibility = rule.visibility_level
    positions = rule.allowed_committee_positions or []

    if visibility == DocumentVisibilityLevel.COMMITTEE_ONLY:
        return active_committee_profile(user) is not None

    if visibility == DocumentVisibilityLevel.FINANCE_ONLY:
        return _committee_position_allowed(user, ["finance", "accountant"])

    if visibility == DocumentVisibilityLevel.MEMBERS_ONLY:
        return active_member(user) is not None

    if visibility == DocumentVisibilityLevel.PUBLIC:
        return True

    if visibility == DocumentVisibilityLevel.CUSTOM_RULE:
        if positions and _committee_position_allowed(user, positions):
            return True

        member = active_member(user)
        if member is None:
            return False

        allowed_types = rule.allowed_membership_types.all()
        if not allowed_types.exists():
            return False
        return allowed_types.filter(pk=member.membership_type_id).exists()

    return False


def can_user_download_document(user: Any, document: Document) -> bool:
    """Return whether the user can download the current document file."""
    rule = getattr(document, "access_rule", None)
    if rule is not None and not rule.allow_download:
        return False
    return can_user_access_document(user, document)


def can_user_view_versions(user: Any, document: Document) -> bool:
    """Return whether the user may inspect version history."""
    if can_manage_documents(user):
        return True
    rule = getattr(document, "access_rule", None)
    if rule is None or not rule.allow_version_history:
        return False
    return can_user_access_document(user, document)
