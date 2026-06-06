from __future__ import annotations

from typing import Any


def _is_authenticated(user: Any) -> bool:
    """Return whether a user-like object is authenticated."""
    return bool(user and getattr(user, "is_authenticated", False))


def is_super_admin(user: Any) -> bool:
    """Return True for Django superusers or future super-admin roles."""
    if not _is_authenticated(user):
        return False

    if getattr(user, "is_superuser", False):
        return True

    role = getattr(user, "role", None)
    return str(role).lower() in {"super_admin", "super-admin"}


def is_committee_member(user: Any) -> bool:
    """Return True for future committee users without importing accounts."""
    if not _is_authenticated(user):
        return False

    if getattr(user, "is_committee_member", False):
        return True

    committee_profile = getattr(user, "committee_profile", None)
    if committee_profile is not None:
        return bool(getattr(committee_profile, "is_active", True))

    groups = getattr(user, "groups", None)
    if groups is None or not hasattr(groups, "filter"):
        return False

    return groups.filter(name__iexact="committee").exists()


def has_committee_position(user: Any, position: str) -> bool:
    """Return True when a user has a named committee position."""
    if not position or not is_committee_member(user):
        return False

    normalized_position = position.strip().lower()
    committee_profile = getattr(user, "committee_profile", None)
    if committee_profile is not None:
        profile_position = getattr(committee_profile, "position", "")
        return str(profile_position).strip().lower() == normalized_position

    positions = getattr(user, "committee_positions", None)
    if positions is None or not hasattr(positions, "filter"):
        return False

    return positions.filter(name__iexact=position, is_active=True).exists()
