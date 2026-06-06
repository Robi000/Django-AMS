from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.text import get_valid_filename

from .constants import (
    ALLOWED_DOCUMENT_EXTENSIONS,
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_UPLOAD_EXTENSIONS,
    DEFAULT_MAX_UPLOAD_SIZE_BYTES,
)


def _file_name(uploaded_file: object) -> str:
    """Return the uploaded file name as a string."""
    return str(getattr(uploaded_file, "name", "") or "")


def _extension(uploaded_file: object) -> str:
    """Return a normalized lowercase file extension."""
    return Path(_file_name(uploaded_file)).suffix.lower()


def _validate_extension(uploaded_file: object, allowed_extensions: frozenset):
    """Validate a file against an explicit extension allowlist."""
    extension = _extension(uploaded_file)

    if not extension:
        raise ValidationError(
            "Uploaded file must include a file extension.",
            code="missing_file_extension",
        )

    if extension not in allowed_extensions:
        allowed = ", ".join(sorted(allowed_extensions))
        raise ValidationError(
            f"Unsupported file extension '{extension}'. "
            f"Allowed extensions: {allowed}.",
            code="unsupported_file_extension",
        )


def validate_file_size(uploaded_file: object) -> None:
    """Validate that an uploaded file does not exceed configured limits."""
    max_size = getattr(
        settings,
        "MAX_UPLOAD_SIZE_BYTES",
        DEFAULT_MAX_UPLOAD_SIZE_BYTES,
    )
    file_size = getattr(uploaded_file, "size", 0)

    if file_size > max_size:
        max_size_mb = max_size / (1024 * 1024)
        raise ValidationError(
            f"File size must not exceed {max_size_mb:g} MB.",
            code="file_too_large",
        )


def validate_file_extension(uploaded_file: object) -> None:
    """Validate an uploaded file against the global upload allowlist."""
    allowed_extensions = getattr(
        settings,
        "ALLOWED_UPLOAD_EXTENSIONS",
        ALLOWED_UPLOAD_EXTENSIONS,
    )
    _validate_extension(uploaded_file, allowed_extensions)


def validate_image_extension(uploaded_file: object) -> None:
    """Validate an uploaded file as an allowed image."""
    _validate_extension(uploaded_file, ALLOWED_IMAGE_EXTENSIONS)


def validate_document_extension(uploaded_file: object) -> None:
    """Validate an uploaded file as an allowed document."""
    _validate_extension(uploaded_file, ALLOWED_DOCUMENT_EXTENSIONS)


def validate_safe_upload_name(uploaded_file: object) -> None:
    """Reject unsafe upload names before storage sees them."""
    file_name = _file_name(uploaded_file)
    if not file_name:
        raise ValidationError(
            "Uploaded file must include a file name.",
            code="missing_file_name",
        )

    if "\x00" in file_name:
        raise ValidationError(
            "Uploaded file name contains invalid characters.",
            code="invalid_file_name",
        )

    if "/" in file_name or "\\" in file_name:
        raise ValidationError(
            "Uploaded file name must not include path separators.",
            code="unsafe_file_name",
        )

    if file_name in {".", ".."} or len(file_name) > 255:
        raise ValidationError(
            "Uploaded file name is not safe.",
            code="unsafe_file_name",
        )

    safe_name = get_valid_filename(file_name)
    if not safe_name or safe_name in {".", ".."}:
        raise ValidationError(
            "Uploaded file name is not safe.",
            code="unsafe_file_name",
        )
