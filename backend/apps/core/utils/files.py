from __future__ import annotations

from pathlib import Path, PurePosixPath
from uuid import uuid4

from django.utils import timezone
from django.utils.text import get_valid_filename, slugify


def _safe_extension(filename: str) -> str:
    """Return a normalized, lowercase extension from an upload name."""
    return Path(filename).suffix.lower()


def _safe_stem(filename: str) -> str:
    """Return a storage-safe stem for readability in upload paths."""
    stem = Path(filename).stem
    slug = slugify(stem)
    cleaned = get_valid_filename(slug)
    return cleaned or "upload"


def _dated_upload_path(module: str, filename: str) -> str:
    """Build a collision-resistant POSIX storage path."""
    now = timezone.localtime(timezone.now())
    extension = _safe_extension(filename)
    safe_stem = _safe_stem(filename)
    unique_name = f"{uuid4().hex}-{safe_stem}{extension}"
    path = PurePosixPath(
        module,
        str(now.year),
        f"{now.month:02d}",
        f"{now.day:02d}",
        unique_name,
    )
    return path.as_posix()


def generate_uuid_filename(filename: str) -> str:
    """Return a UUID filename while preserving a safe file extension."""
    extension = _safe_extension(filename)
    return f"{uuid4()}{extension}"


def _dated_uuid_upload_path(module: str, filename: str) -> str:
    """Build a date-partitioned upload path using UUID-only filenames."""
    now = timezone.localtime(timezone.now())
    path = PurePosixPath(
        module,
        str(now.year),
        f"{now.month:02d}",
        f"{now.day:02d}",
        generate_uuid_filename(filename),
    )
    return path.as_posix()


def profile_upload_path(instance: object, filename: str) -> str:
    """Return a safe path for profile image uploads."""
    return _dated_upload_path("profiles", filename)


def member_document_upload_path(instance: object, filename: str) -> str:
    """Return a safe path for member document uploads."""
    return _dated_upload_path("members/documents", filename)


def publication_upload_path(instance: object, filename: str) -> str:
    """Return a safe path for publication assets."""
    return _dated_upload_path("publications", filename)


def publication_attachment_upload_path(
    instance: object,
    filename: str,
) -> str:
    """Return a date-partitioned path for publication attachments."""
    return _dated_uuid_upload_path("publications", filename)


def certificate_upload_path(instance: object, filename: str) -> str:
    """Return a safe path for generated certificate files."""
    return _dated_upload_path("certificates", filename)


def certificate_qr_upload_path(instance: object, filename: str) -> str:
    """Return a date-partitioned path for generated certificate QR images."""
    return _dated_uuid_upload_path("certificates/qr", filename)


def finance_attachment_upload_path(instance: object, filename: str) -> str:
    """Return a safe path for finance attachments."""
    return _dated_upload_path("finance/attachments", filename)


def document_version_upload_path(instance: object, filename: str) -> str:
    """Return a safe path for versioned document files."""
    return _dated_upload_path("documents/versions", filename)
