from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.documents.models import (
    DocumentAccessLog,
    DocumentVisibilityLevel,
)
from apps.documents.services import DocumentService
from tests.factories.documents_factories import DocumentCategoryFactory

pytestmark = [pytest.mark.django_db, pytest.mark.security]


def test_secure_download_blocks_unauthorized_user(
    api_client, committee_user, user
):
    document = DocumentService.create_document(
        actor=committee_user,
        title="Committee Secure Document",
        category=DocumentCategoryFactory(),
        uploaded_file=SimpleUploadedFile(
            "secure.pdf",
            b"%PDF-1.4\nsecure",
            content_type="application/pdf",
        ),
        requires_approval=False,
        visibility_level=DocumentVisibilityLevel.COMMITTEE_ONLY,
    )
    api_client.force_authenticate(user)

    response = api_client.get(
        reverse(
            "document-download", kwargs={"version": "v1", "pk": document.id}
        )
    )

    assert response.status_code == 403
    assert DocumentAccessLog.objects.filter(
        document=document,
        status=DocumentAccessLog.Status.DENIED,
    ).exists()


def test_secure_download_streams_file_for_committee(
    api_client, committee_user
):
    document = DocumentService.create_document(
        actor=committee_user,
        title="Committee Download Document",
        category=DocumentCategoryFactory(),
        uploaded_file=SimpleUploadedFile(
            "download.pdf",
            b"%PDF-1.4\ndownload",
            content_type="application/pdf",
        ),
        requires_approval=False,
        visibility_level=DocumentVisibilityLevel.COMMITTEE_ONLY,
    )
    api_client.force_authenticate(committee_user)

    response = api_client.get(
        reverse(
            "document-download", kwargs={"version": "v1", "pk": document.id}
        )
    )

    assert response.status_code == 200
    assert "url" not in getattr(response, "data", {})
    assert response.streaming is True
    response.close()


def test_new_version_preserves_old_version(committee_user):
    document = DocumentService.create_document(
        actor=committee_user,
        title="Versioned Document",
        category=DocumentCategoryFactory(),
        uploaded_file=SimpleUploadedFile(
            "v1.pdf",
            b"%PDF-1.4\nv1",
            content_type="application/pdf",
        ),
        requires_approval=False,
    )
    DocumentService.upload_new_version(
        document=document,
        actor=committee_user,
        uploaded_file=SimpleUploadedFile(
            "v2.pdf",
            b"%PDF-1.4\nv2",
            content_type="application/pdf",
        ),
        change_summary="Second version.",
    )
    document.refresh_from_db()

    assert document.versions.count() == 2
    assert document.current_version.version_number == 2
    assert document.versions.filter(is_active_version=True).count() == 1


def test_soft_delete_preserves_versions(committee_user):
    document = DocumentService.create_document(
        actor=committee_user,
        title="Soft Delete Document",
        category=DocumentCategoryFactory(),
        uploaded_file=SimpleUploadedFile(
            "delete.pdf",
            b"%PDF-1.4\ndelete",
            content_type="application/pdf",
        ),
        requires_approval=False,
    )

    DocumentService.soft_delete_document(
        document=document, actor=committee_user
    )

    assert document.versions.count() == 1
    document.refresh_from_db()
    assert document.is_deleted is True
