from __future__ import annotations

from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.certificates.permissions import (
    can_manage_certificates,
    can_view_certificate,
)


class CertificatePermission(BasePermission):
    """Committee-only management with member-only self access."""

    def has_permission(self, request, view) -> bool:
        action = getattr(view, "action", "")
        if action == "my":
            return bool(getattr(request.user, "is_authenticated", False))
        if action in {"create", "list", "revoke"}:
            return can_manage_certificates(request.user)
        if request.method in SAFE_METHODS:
            return bool(getattr(request.user, "is_authenticated", False))
        return can_manage_certificates(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return can_view_certificate(request.user, obj)
        return can_manage_certificates(request.user)
