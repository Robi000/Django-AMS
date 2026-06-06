from __future__ import annotations

from rest_framework.permissions import BasePermission

from apps.approvals import services
from apps.core.utils.permissions import is_committee_member, is_super_admin


class CanVoteOnApprovals(BasePermission):
    """Allow voting to committee members and super admins only."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return is_super_admin(user) or is_committee_member(user)


class CanViewApprovalRecords(BasePermission):
    """Allow users to view only approval records they are entitled to see."""

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        approval_request = getattr(obj, "approval_request", obj)
        return services.user_can_view_request(request.user, approval_request)


class CanViewApprovalAudit(BasePermission):
    """Allow audit log access to governance users only."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return is_super_admin(user) or is_committee_member(user)
