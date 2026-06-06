from __future__ import annotations

from typing import Iterable

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.core.choices import DocumentStatus
from apps.documents.models import (
    Document,
    DocumentAccessRule,
    DocumentAuditLog,
    DocumentCategory,
    DocumentDepartmentTag,
    DocumentVisibilityLevel,
)
from apps.documents.signals import document_created

from .access_service import (
    AccessService,
    DocumentAccessAction,
    audit_document_event,
)
from .approval_service import DocumentApprovalService
from .download_service import DownloadService
from .version_service import VersionService


class DocumentService:
    """Compatibility facade for document domain services."""

    @staticmethod
    def _require_manager(user) -> None:
        if not AccessService.is_committee(user):
            raise PermissionDenied(
                "Only executive committee users can manage documents."
            )

    @staticmethod
    def _next_document_number() -> str:
        """Generate a unique yearly human-readable document number."""
        year = timezone.localdate().year
        prefix = f"DOC-{year}-"
        last_number = (
            Document.all_objects.select_for_update()
            .filter(document_number__startswith=prefix)
            .order_by("-document_number")
            .values_list("document_number", flat=True)
            .first()
        )
        sequence = 1
        if last_number:
            try:
                sequence = int(last_number.rsplit("-", 1)[1]) + 1
            except (IndexError, ValueError):
                sequence = (
                    Document.all_objects.filter(
                        document_number__startswith=prefix
                    ).count()
                    + 1
                )
        while True:
            document_number = f"{prefix}{sequence:04d}"
            if not Document.all_objects.filter(
                document_number=document_number
            ).exists():
                return document_number
            sequence += 1

    @classmethod
    @transaction.atomic
    def create_document(
        cls,
        *,
        actor,
        title: str,
        category: DocumentCategory,
        uploaded_file,
        description: str = "",
        department_tags: Iterable[DocumentDepartmentTag] | None = None,
        change_summary: str = "Initial version.",
        requires_approval: bool = True,
        visibility_level: str = DocumentVisibilityLevel.COMMITTEE_ONLY,
        allow_download: bool = True,
        allow_version_history: bool = False,
    ) -> Document:
        """Create a document, first version, access rule, and approval hook."""
        cls._require_manager(actor)
        document = Document.objects.create(
            document_number=cls._next_document_number(),
            title=title,
            description=description,
            category=category,
            owner=actor,
            status=(
                DocumentStatus.REVIEW
                if requires_approval
                else DocumentStatus.APPROVED
            ),
            requires_approval=requires_approval,
        )
        if department_tags is not None:
            document.department_tags.set(department_tags)

        VersionService._validate_upload(uploaded_file)
        version = VersionService._create_version(
            document=document,
            uploaded_file=uploaded_file,
            uploaded_by=actor,
            change_summary=change_summary,
        )
        DocumentAccessRule.objects.create(
            document=document,
            visibility_level=visibility_level,
            allow_download=allow_download,
            allow_version_history=allow_version_history,
        )
        audit_document_event(
            document=document,
            version=version,
            action=DocumentAuditLog.Action.CREATED,
            actor=actor,
            metadata={"document_number": document.document_number},
        )
        if requires_approval:
            DocumentApprovalService.submit_for_approval(document, actor)

        document_created.send(
            sender=Document,
            document=document,
            actor=actor,
        )
        return document

    @classmethod
    @transaction.atomic
    def update_document(
        cls,
        *,
        document: Document,
        actor,
        title: str | None = None,
        description: str | None = None,
        category: DocumentCategory | None = None,
        department_tags: Iterable[DocumentDepartmentTag] | None = None,
    ) -> Document:
        """Update document metadata without touching immutable versions."""
        cls._require_manager(actor)
        if document.is_deleted:
            raise ValidationError("Deleted documents cannot be updated.")
        if title is not None:
            document.title = title
        if description is not None:
            document.description = description
        if category is not None:
            document.category = category
        document.full_clean()
        document.save()
        if department_tags is not None:
            document.department_tags.set(department_tags)
        audit_document_event(
            document=document,
            action=DocumentAuditLog.Action.METADATA_UPDATED,
            actor=actor,
        )
        return document

    @classmethod
    def can_user_access_document(
        cls,
        user,
        document: Document,
        action: str = DocumentAccessAction.VIEW,
    ) -> bool:
        """Expose access checks through the domain facade."""
        return AccessService.can_user_access_document(user, document, action)

    @classmethod
    def require_access(
        cls,
        *,
        user,
        document: Document,
        request=None,
        download: bool = False,
        version_history: bool = False,
    ) -> None:
        """Backward-compatible access enforcement wrapper."""
        action = DocumentAccessAction.VIEW
        if download:
            action = DocumentAccessAction.DOWNLOAD
        if version_history:
            action = DocumentAccessAction.VERSION_HISTORY
        AccessService.enforce(
            user=user,
            document=document,
            action=action,
            request=request,
        )

    @classmethod
    def build_download_response(
        cls, *, document: Document, actor, request=None
    ):
        """Backward-compatible secure download wrapper."""
        return DownloadService.secure_download(
            document_id=document.id,
            user=actor,
            request=request,
        )

    @classmethod
    @transaction.atomic
    def update_access_rule(
        cls,
        *,
        document: Document,
        actor,
        visibility_level: str | None = None,
        allowed_membership_types=None,
        allowed_committee_positions: list[str] | None = None,
        allow_download: bool | None = None,
        allow_version_history: bool | None = None,
    ) -> DocumentAccessRule:
        """Update document access configuration."""
        cls._require_manager(actor)
        rule, _created = DocumentAccessRule.objects.get_or_create(
            document=document
        )
        if visibility_level is not None:
            rule.visibility_level = visibility_level
        if allowed_committee_positions is not None:
            rule.allowed_committee_positions = allowed_committee_positions
        if allow_download is not None:
            rule.allow_download = allow_download
        if allow_version_history is not None:
            rule.allow_version_history = allow_version_history
        rule.full_clean()
        rule.save()
        if allowed_membership_types is not None:
            rule.allowed_membership_types.set(allowed_membership_types)
        audit_document_event(
            document=document,
            action=DocumentAuditLog.Action.ACCESS_RULE_UPDATED,
            actor=actor,
            metadata={"visibility_level": rule.visibility_level},
        )
        return rule

    @classmethod
    @transaction.atomic
    def soft_delete_document(cls, *, document: Document, actor) -> Document:
        """Soft-delete a document while preserving versions."""
        cls._require_manager(actor)
        document.soft_delete()
        audit_document_event(
            document=document,
            action=DocumentAuditLog.Action.SOFT_DELETED,
            actor=actor,
        )
        return document

    @classmethod
    def upload_new_version(
        cls,
        *,
        document: Document,
        actor,
        uploaded_file,
        change_summary: str = "",
    ):
        """Backward-compatible version upload wrapper."""
        return VersionService.upload_version(
            document=document,
            file=uploaded_file,
            user=actor,
            change_summary=change_summary,
        )

    submit_for_approval = DocumentApprovalService.submit_for_approval
