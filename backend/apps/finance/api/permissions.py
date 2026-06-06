from __future__ import annotations

from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.finance.permissions import can_manage_finance


class FinancePermission(BasePermission):
    """Restrict finance records to authorized finance governance users."""

    def has_permission(self, request, view) -> bool:
        return can_manage_finance(request.user)


class FinanceAttachmentPermission(BasePermission):
    """Protect private finance attachments from public URL access."""

    def has_permission(self, request, view) -> bool:
        return can_manage_finance(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        return can_manage_finance(request.user)


class FinanceReadOnlyOrManagerPermission(BasePermission):
    """Allow finance managers to write and authenticated governance reads."""

    def has_permission(self, request, view) -> bool:
        if request.method in SAFE_METHODS:
            return can_manage_finance(request.user)
        return can_manage_finance(request.user)
