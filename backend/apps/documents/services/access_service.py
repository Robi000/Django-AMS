from __future__ import annotations

from enum import StrEnum
from typing import Any

from django.core.exceptions import PermissionDenied

from apps.core.choices import DocumentStatus
from apps.documents.models import (
    Document,
    DocumentAccessLog,
    DocumentAuditLog,
    DocumentVisibilityLevel,
)
from apps.documents.permissions import (
    active_committee_profile,
    active_member,
    can_manage_documents,
)


class DocumentAccessAction(StrEnum):
    """Supported document access operations."""

    VIEW = "view"
    DOWNLOAD = "download"
    VERSION_HISTORY = "version_history"


def request_ip(request) -> str | None:
    """Extract the client IP address from a request."""
    if request is None:
        return None
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def request_user_agent(request) -> str:
    """Extract user-agent from a request."""
    if request is None:
        return ""
    return request.META.get("HTTP_USER_AGENT", "")


def audit_document_event(
    *,
    document: Document | None,
    action: str,
    actor=None,
    version=None,
    request=None,
    metadata: dict[str, Any] | None = None,
) -> DocumentAuditLog:
    """Write one immutable document lifecycle/security audit entry."""
    return DocumentAuditLog.objects.create(
        document=document,
        version=version,
        action=action,
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        ip_address=request_ip(request),
        user_agent=request_user_agent(request),
        metadata=metadata or {},
    )


class AccessService:
    """Central access-control engine for secure documents."""

    @staticmethod
    def is_owner(user, document: Document) -> bool:
        """Return whether the user owns the document."""
        return bool(
            getattr(user, "is_authenticated", False)
            and document.owner_id == getattr(user, "id", None)
        )

    @staticmethod
    def is_committee(user) -> bool:
        """Return whether the user has governance override access."""
        return can_manage_documents(user)

    @classmethod
    def can_edit_document(cls, user, document: Document) -> bool:
        """Return whether a user may edit/upload versions for a document."""
        if document.is_deleted or document.status == DocumentStatus.ARCHIVED:
            return False
        return cls.is_committee(user) or cls.is_owner(user, document)

    @classmethod
    def _passes_approval_gate(cls, user, document: Document) -> bool:
        """Enforce approval before non-governance visibility."""
        approval_required = (
            document.requires_approval
            or document.status == DocumentStatus.REVIEW
        )
        if not approval_required:
            return True
        if document.status == DocumentStatus.APPROVED:
            return True
        return cls.is_committee(user) or cls.is_owner(user, document)

    @staticmethod
    def _committee_position_allowed(user, positions: list[str]) -> bool:
        """Return whether a user holds one of the configured positions."""
        profile = active_committee_profile(user)
        if profile is None:
            return False
        if not positions:
            return True
        return profile.position in {str(position) for position in positions}

    @classmethod
    def _passes_visibility_rule(cls, user, document: Document) -> bool:
        """Evaluate the document access rule after approval checks."""
        if cls.is_committee(user):
            return True
        if cls.is_owner(user, document):
            return True

        rule = getattr(document, "access_rule", None)
        if rule is None:
            return False

        visibility = rule.visibility_level
        if visibility == DocumentVisibilityLevel.PUBLIC:
            return True

        member = active_member(user)
        if visibility == DocumentVisibilityLevel.MEMBERS_ONLY:
            return member is not None

        if visibility == DocumentVisibilityLevel.COMMITTEE_ONLY:
            return False

        if visibility == DocumentVisibilityLevel.FINANCE_ONLY:
            return cls._committee_position_allowed(
                user,
                ["finance", "accountant"],
            )

        if visibility == DocumentVisibilityLevel.CUSTOM_RULE:
            positions = rule.allowed_committee_positions or []
            if positions and cls._committee_position_allowed(user, positions):
                return True
            if member is None:
                return False
            allowed_types = rule.allowed_membership_types.all()
            return allowed_types.filter(pk=member.membership_type_id).exists()

        return False

    @classmethod
    def can_user_access_document(
        cls,
        user,
        document: Document,
        action: str = DocumentAccessAction.VIEW,
    ) -> bool:
        """Return whether a user may perform an action on a document."""
        if document.is_deleted:
            return False
        if not cls._passes_approval_gate(user, document):
            return False
        if not cls._passes_visibility_rule(user, document):
            return False

        if cls.is_committee(user):
            return True

        rule = getattr(document, "access_rule", None)
        if action == DocumentAccessAction.DOWNLOAD:
            return bool(rule and rule.allow_download)
        if action == DocumentAccessAction.VERSION_HISTORY:
            return bool(rule and rule.allow_version_history)
        return True

    @staticmethod
    def log_access(
        *,
        document: Document | None,
        user,
        action: str,
        status: str,
        request=None,
    ) -> DocumentAccessLog:
        """Write one append-only access log entry."""
        return DocumentAccessLog.objects.create(
            document=document,
            user=user if getattr(user, "is_authenticated", False) else None,
            action=action,
            status=status,
            ip_address=request_ip(request),
            user_agent=request_user_agent(request),
        )

    @classmethod
    def enforce(
        cls,
        *,
        user,
        document: Document,
        action: str,
        request=None,
        log_success: bool = False,
    ) -> None:
        """Raise PermissionDenied and log denied attempts."""
        if cls.can_user_access_document(user, document, action):
            if log_success:
                cls.log_access(
                    document=document,
                    user=user,
                    action=action,
                    status=DocumentAccessLog.Status.SUCCESS,
                    request=request,
                )
            return

        cls.log_access(
            document=document,
            user=user,
            action=action,
            status=DocumentAccessLog.Status.DENIED,
            request=request,
        )
        audit_document_event(
            document=document,
            action=DocumentAuditLog.Action.ACCESS_DENIED,
            actor=user,
            request=request,
            metadata={"action": action},
        )
        raise PermissionDenied("You do not have access to this document.")
