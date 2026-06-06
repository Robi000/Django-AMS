from __future__ import annotations

from django.core.exceptions import ValidationError
from django.http import FileResponse

from apps.documents.models import Document, DocumentAccessLog, DocumentAuditLog
from apps.documents.signals import document_downloaded

from .access_service import (
    AccessService,
    DocumentAccessAction,
    audit_document_event,
)


class DownloadService:
    """Secure file streaming service for controlled document files."""

    @classmethod
    def secure_download(
        cls,
        *,
        document_id,
        user,
        request=None,
    ) -> FileResponse:
        """Validate access, log attempt, and stream the current version."""
        document = Document.objects.select_related("current_version").get(
            pk=document_id
        )
        AccessService.enforce(
            user=user,
            document=document,
            action=DocumentAccessAction.DOWNLOAD,
            request=request,
        )
        version = document.current_version
        if version is None:
            raise ValidationError("Document does not have a current version.")

        AccessService.log_access(
            document=document,
            user=user,
            action=DocumentAccessAction.DOWNLOAD,
            status=DocumentAccessLog.Status.SUCCESS,
            request=request,
        )
        audit_document_event(
            document=document,
            version=version,
            action=DocumentAuditLog.Action.DOWNLOADED,
            actor=user,
            request=request,
        )
        document_downloaded.send(
            sender=Document,
            document=document,
            actor=user,
        )
        return FileResponse(
            version.file.open("rb"),
            as_attachment=True,
            filename=version.file_name,
        )
