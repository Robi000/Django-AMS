from __future__ import annotations

import factory
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.core.choices import DocumentStatus
from apps.documents.models import (
    Document,
    DocumentAccessRule,
    DocumentCategory,
    DocumentDepartmentTag,
    DocumentVersion,
    DocumentVisibilityLevel,
)

from .accounts_factories import CommitteeUserFactory


def pdf_upload(name: str = "document.pdf") -> SimpleUploadedFile:
    """Return a small valid-looking PDF upload for tests."""
    return SimpleUploadedFile(
        name,
        b"%PDF-1.4\n% Test document\n",
        content_type="application/pdf",
    )


class DocumentCategoryFactory(factory.django.DjangoModelFactory):
    """Document category factory."""

    class Meta:
        model = DocumentCategory
        django_get_or_create = ("name",)

    name = factory.Sequence(lambda n: f"Policy {n}")
    is_active = True


class DocumentDepartmentTagFactory(factory.django.DjangoModelFactory):
    """Document department tag factory."""

    class Meta:
        model = DocumentDepartmentTag
        django_get_or_create = ("name",)

    name = factory.Sequence(lambda n: f"Governance {n}")


class DocumentFactory(factory.django.DjangoModelFactory):
    """Logical document container factory."""

    class Meta:
        model = Document
        skip_postgeneration_save = True

    document_number = factory.Sequence(lambda n: f"DOC-2026-{n:04d}")
    title = factory.Sequence(lambda n: f"Document {n}")
    description = "Governance document."
    category = factory.SubFactory(DocumentCategoryFactory)
    owner = factory.SubFactory(CommitteeUserFactory)
    status = DocumentStatus.APPROVED
    requires_approval = False

    @factory.post_generation
    def access_rule(self, create, extracted, **kwargs):
        if create and extracted is not False:
            DocumentAccessRule.objects.get_or_create(
                document=self,
                defaults={
                    "visibility_level": DocumentVisibilityLevel.COMMITTEE_ONLY,
                    "allow_download": True,
                    "allow_version_history": False,
                },
            )


class DocumentVersionFactory(factory.django.DjangoModelFactory):
    """Immutable document version factory."""

    class Meta:
        model = DocumentVersion
        skip_postgeneration_save = True

    document = factory.SubFactory(DocumentFactory)
    version_number = 1
    file = factory.LazyFunction(pdf_upload)
    file_name = "document.pdf"
    change_summary = "Initial version."
    uploaded_by = factory.SelfAttribute("document.owner")
    uploaded_at = factory.LazyFunction(timezone.now)
    is_active_version = True

    @factory.post_generation
    def set_current(self, create, extracted, **kwargs):
        if create and extracted is not False:
            self.document.current_version = self
            self.document.save(update_fields=["current_version", "updated_at"])
