from __future__ import annotations

from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.core.utils.permissions import is_committee_member, is_super_admin
from apps.publications.permissions import (
    can_edit_publication,
    can_moderate_publication,
    can_view_publication,
    is_publication_author,
)


class PublicationPermission(BasePermission):
    """Publication access rules for public, author, and committee use."""

    def has_permission(self, request, view) -> bool:
        action = getattr(view, "action", "")
        if request.method in SAFE_METHODS:
            return True
        if not request.user or not request.user.is_authenticated:
            return False
        if action in {"request_revision", "archive"}:
            return can_moderate_publication(request.user)
        return True

    def has_object_permission(self, request, view, obj) -> bool:
        action = getattr(view, "action", "")
        if request.method in SAFE_METHODS:
            return can_view_publication(request.user, obj)
        if action in {"submit", "partial_update", "update", "destroy"}:
            return can_edit_publication(
                request.user, obj
            ) or is_publication_author(request.user, obj)
        if action in {"request_revision", "archive"}:
            return can_moderate_publication(request.user)
        if action == "react":
            return can_view_publication(request.user, obj)
        return is_super_admin(request.user) or is_committee_member(
            request.user
        )


class PublicationTaxonomyPermission(BasePermission):
    """Allow taxonomy reads broadly and writes to governance users."""

    def has_permission(self, request, view) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return is_super_admin(request.user) or is_committee_member(
            request.user
        )


class PublicationReactionPermission(BasePermission):
    """Restrict reaction records to owners and governance users."""

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        if is_super_admin(request.user) or is_committee_member(request.user):
            return True
        member = getattr(request.user, "member", None)
        return bool(member and obj.member_id == member.id)
