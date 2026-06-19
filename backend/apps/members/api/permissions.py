from __future__ import annotations

from typing import Any

from django.core.exceptions import ObjectDoesNotExist
from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.core.utils.permissions import is_committee_member, is_super_admin


MEMBERSHIP_TYPE_MANAGER_POSITIONS = {
    "president",
    "deputy_president",
    "secretary",
    "finance",
    "accountant",
}


def _active_committee_profile(user: Any) -> Any | None:
    """Return the user's active committee profile when one exists."""
    try:
        profile = getattr(user, "committee_profile", None)
    except ObjectDoesNotExist:
        return None

    if profile and getattr(profile, "is_active", False):
        return profile

    return None


def _is_owner(user: Any, obj: Any) -> bool:
    """Return whether a user owns a membership-domain object."""
    if not getattr(user, "is_authenticated", False):
        return False

    if getattr(obj, "user_id", None) == user.id:
        return True
    if getattr(obj, "applicant_id", None) == user.id:
        return True

    member = getattr(obj, "member", None)
    if member is not None and getattr(member, "user_id", None) == user.id:
        return True

    application = getattr(obj, "application", None)
    if (
        application is not None
        and getattr(application, "applicant_id", None) == user.id
    ):
        return True

    return False


class IsCommitteeMember(BasePermission):
    """Allow access only to committee members or super admins."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return is_super_admin(user) or is_committee_member(user)


class IsMemberOrOwner(BasePermission):
    """Allow owners to read their records and committee users full access."""

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        if is_super_admin(request.user) or is_committee_member(request.user):
            return True

        if request.method not in SAFE_METHODS:
            return False

        return _is_owner(request.user, obj)


class IsSuperAdminOrReadOnly(BasePermission):
    """Permit read-only access broadly and writes to super admins."""

    def has_permission(self, request, view) -> bool:
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return is_super_admin(request.user)


def can_manage_membership_types(user: Any) -> bool:
    """Return whether a user may administer membership type records."""
    if is_super_admin(user):
        return True

    if not is_committee_member(user):
        return False

    profile = _active_committee_profile(user)
    position = str(getattr(profile, "position", "")).strip().lower()

    return bool(
        profile
        and position in MEMBERSHIP_TYPE_MANAGER_POSITIONS
    )


class CanManageMembershipTypes(BasePermission):
    """Allow active catalogue reads and governance-only writes."""

    def has_permission(self, request, view) -> bool:
        if not bool(request.user and request.user.is_authenticated):
            return False

        if request.method in SAFE_METHODS:
            return True

        return can_manage_membership_types(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return True

        return can_manage_membership_types(request.user)
