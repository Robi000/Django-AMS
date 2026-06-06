from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.core.choices import DocumentStatus
from apps.core.validators import (
    validate_document_extension,
    validate_file_extension,
    validate_file_size,
    validate_safe_upload_name,
)
from apps.documents.models import Document, DocumentAuditLog, DocumentVersion
from apps.documents.signals import document_version_uploaded

from .access_service import AccessService, audit_document_event


class VersionService:
    """Secure immutable version upload service."""

    @staticmethod
    def _validate_upload(uploaded_file) -> None:
        """Run core upload validators explicitly before model persistence."""
        validate_file_size(uploaded_file)
        validate_safe_upload_name(uploaded_file)
        validate_file_extension(uploaded_file)
        validate_document_extension(uploaded_file)

    @classmethod
    def _create_version(
        cls,
        *,
        document: Document,
        uploaded_file,
        uploaded_by,
        change_summary: str = "",
    ) -> DocumentVersion:
        """Create a new immutable version and activate it."""
        previous_active = document.versions.filter(
            is_active_version=True
        ).first()
        next_number = (
            document.versions.order_by("-version_number")
            .values_list("version_number", flat=True)
            .first()
            or 0
        ) + 1
        if previous_active is not None:
            previous_active.is_active_version = False
            previous_active.save(update_fields=["is_active_version"])

        version = DocumentVersion.objects.create(
            document=document,
            version_number=next_number,
            file=uploaded_file,
            file_name=getattr(uploaded_file, "name", ""),
            change_summary=change_summary,
            uploaded_by=uploaded_by,
            is_active_version=True,
        )
        document.current_version = version
        document.save(update_fields=["current_version", "updated_at"])
        return version

    @classmethod
    @transaction.atomic
    def upload_version(
        cls,
        *,
        document: Document,
        file,
        user,
        change_summary: str = "",
    ) -> DocumentVersion:
        """Upload a new version without overwriting existing files."""
        if not AccessService.can_edit_document(user, document):
            from django.core.exceptions import PermissionDenied

            raise PermissionDenied("You cannot upload versions here.")
        if document.is_deleted:
            raise ValidationError("Deleted documents cannot receive versions.")
        if document.status == DocumentStatus.ARCHIVED:
            raise ValidationError(
                "Archived documents cannot receive versions."
            )

        cls._validate_upload(file)
        version = cls._create_version(
            document=document,
            uploaded_file=file,
            uploaded_by=user,
            change_summary=change_summary,
        )
        audit_document_event(
            document=document,
            version=version,
            action=DocumentAuditLog.Action.VERSION_UPLOADED,
            actor=user,
        )

        if document.requires_approval:
            document.status = DocumentStatus.REVIEW
            document.save(update_fields=["status", "updated_at"])
            from .approval_service import DocumentApprovalService

            DocumentApprovalService.submit_for_approval(document, user)

        document_version_uploaded.send(
            sender=Document,
            document=document,
            version=version,
            actor=user,
        )
        return version
