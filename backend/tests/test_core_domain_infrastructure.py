from __future__ import annotations

import re
import uuid
from datetime import date

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, models
from django.db.utils import OperationalError, ProgrammingError
from django.utils import timezone

from apps.core.models import (
    SoftDeleteModel,
    TimeStampedModel,
    UUIDPrimaryKeyModel,
)
from apps.core.utils.files import (
    certificate_upload_path,
    document_version_upload_path,
    finance_attachment_upload_path,
    member_document_upload_path,
    profile_upload_path,
    publication_upload_path,
)
from apps.core.utils.identifiers import (
    generate_certificate_number,
    generate_document_number,
    generate_member_number,
    generate_receipt_number,
)
from apps.core.validators import (
    validate_document_extension,
    validate_file_extension,
    validate_image_extension,
    validate_safe_upload_name,
)


class CoreLifecycleRecord(
    UUIDPrimaryKeyModel,
    TimeStampedModel,
    SoftDeleteModel,
):
    """Concrete test model for abstract core infrastructure."""

    name = models.CharField(max_length=100)

    class Meta:
        app_label = "tests"
        db_table = "tests_core_lifecycle_record"


@pytest.fixture()
def lifecycle_model_table():
    """Create a temporary table for the concrete test model."""
    with connection.schema_editor() as schema_editor:
        try:
            schema_editor.delete_model(CoreLifecycleRecord)
        except (OperationalError, ProgrammingError):
            pass
        schema_editor.create_model(CoreLifecycleRecord)

    try:
        yield CoreLifecycleRecord
    finally:
        with connection.schema_editor() as schema_editor:
            try:
                schema_editor.delete_model(CoreLifecycleRecord)
            except (OperationalError, ProgrammingError):
                pass


@pytest.mark.django_db(transaction=True)
def test_uuid_primary_key_auto_generates(lifecycle_model_table):
    record = lifecycle_model_table.objects.create(name="Alpha")

    assert isinstance(record.id, uuid.UUID)


@pytest.mark.django_db(transaction=True)
def test_timestamps_auto_populate(lifecycle_model_table):
    record = lifecycle_model_table.objects.create(name="Alpha")

    assert record.created_at is not None
    assert record.updated_at is not None
    assert timezone.is_aware(record.created_at)
    assert timezone.is_aware(record.updated_at)


@pytest.mark.django_db(transaction=True)
def test_soft_delete_hides_records_by_default(lifecycle_model_table):
    active_record = lifecycle_model_table.objects.create(name="Active")
    deleted_record = lifecycle_model_table.objects.create(name="Deleted")

    deleted_record.soft_delete()

    assert list(
        lifecycle_model_table.objects.values_list("id", flat=True)
    ) == [active_record.id]
    assert lifecycle_model_table.all_objects.count() == 2
    assert lifecycle_model_table.all_objects.deleted().count() == 1


@pytest.mark.django_db(transaction=True)
def test_soft_delete_restore_works(lifecycle_model_table):
    record = lifecycle_model_table.objects.create(name="Restorable")

    record.soft_delete()
    record.restore()

    record.refresh_from_db()
    assert record.is_deleted is False
    assert record.deleted_at is None
    assert lifecycle_model_table.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_soft_delete_hard_delete_works(lifecycle_model_table):
    record = lifecycle_model_table.objects.create(name="Disposable")

    record.hard_delete()

    assert lifecycle_model_table.all_objects.count() == 0


def test_extension_validators_accept_allowed_files():
    image = SimpleUploadedFile("profile.jpg", b"image")
    document = SimpleUploadedFile("report.pdf", b"document")

    validate_file_extension(image)
    validate_image_extension(image)
    validate_document_extension(document)


def test_extension_validators_reject_wrong_file_types():
    uploaded_file = SimpleUploadedFile("malware.exe", b"unsafe")

    with pytest.raises(ValidationError):
        validate_file_extension(uploaded_file)

    with pytest.raises(ValidationError):
        validate_document_extension(uploaded_file)


def test_safe_upload_name_validator_rejects_path_segments():
    class UnsafeUpload:
        name = "../secret.pdf"

    with pytest.raises(ValidationError):
        validate_safe_upload_name(UnsafeUpload())


def test_identifier_utilities_use_expected_format():
    when = date(2026, 5, 16)

    assert (
        generate_member_number(sequence=1, when=when) == "MEM-20260516-000001"
    )
    assert (
        generate_receipt_number(sequence=2, when=when) == "RCP-202605-000002"
    )
    assert (
        generate_certificate_number(sequence=3, when=when)
        == "CERT-2026-000003"
    )
    assert (
        generate_document_number(sequence=4, when=when)
        == "DOC-20260516-000004"
    )


def test_identifier_utilities_generate_unique_friendly_tokens():
    identifier = generate_member_number()

    assert re.match(r"^MEM-\d{8}-[A-F0-9]{6}$", identifier)


def test_upload_path_helpers_are_safe_and_dated():
    helpers = [
        profile_upload_path,
        member_document_upload_path,
        publication_upload_path,
        certificate_upload_path,
        finance_attachment_upload_path,
        document_version_upload_path,
    ]

    for helper in helpers:
        path = helper(object(), "Unsafe File Name.PDF")
        parts = path.split("/")

        assert "\\" not in path
        assert parts[-1].endswith(".pdf")
        assert re.match(r"^[a-f0-9]{32}-unsafe-file-name\.pdf$", parts[-1])
