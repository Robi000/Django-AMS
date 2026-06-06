from __future__ import annotations

from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.documents.permissions import (
    can_manage_documents,
    can_user_access_document,
)


class DocumentPermission(BasePermission):
    """Allow committee management and policy-controlled document reads."""

    def has_permission(self, request, view) -> bool:
        action = getattr(view, "action", "")
        if action in {"create", "access"}:
            return can_manage_documents(request.user)
        if action in {"versions", "download", "submit_approval"}:
            return True
        if request.method in SAFE_METHODS:
            return True
        return can_manage_documents(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        action = getattr(view, "action", "")
        if action in {"access"}:
            return can_manage_documents(request.user)
        if action in {"versions", "download", "submit_approval"}:
            return True
        if request.method in SAFE_METHODS:
            return can_user_access_document(request.user, obj)
        return can_manage_documents(request.user)


class DocumentTaxonomyPermission(BasePermission):
    """Allow taxonomy reads broadly and writes to committee users."""

    def has_permission(self, request, view) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return can_manage_documents(request.user)
