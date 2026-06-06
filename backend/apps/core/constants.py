from .choices import (
    ApprovalStatus,
    DocumentStatus,
    FinanceStatus,
    MembershipStatus,
    PublicationStatus,
)

BYTES_PER_MEGABYTE = 1024 * 1024

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

DEFAULT_MAX_UPLOAD_SIZE_MB = 10
DEFAULT_MAX_UPLOAD_SIZE_BYTES = DEFAULT_MAX_UPLOAD_SIZE_MB * BYTES_PER_MEGABYTE
DEFAULT_MAX_IMAGE_UPLOAD_SIZE_MB = 5
DEFAULT_MAX_IMAGE_UPLOAD_SIZE_BYTES = (
    DEFAULT_MAX_IMAGE_UPLOAD_SIZE_MB * BYTES_PER_MEGABYTE
)

ALLOWED_DOCUMENT_EXTENSIONS = frozenset(
    {
        ".csv",
        ".doc",
        ".docx",
        ".odt",
        ".pdf",
        ".rtf",
        ".txt",
        ".xls",
        ".xlsx",
    }
)

ALLOWED_IMAGE_EXTENSIONS = frozenset(
    {
        ".gif",
        ".jpeg",
        ".jpg",
        ".png",
        ".webp",
    }
)

ALLOWED_UPLOAD_EXTENSIONS = frozenset(
    ALLOWED_DOCUMENT_EXTENSIONS | ALLOWED_IMAGE_EXTENSIONS
)

SUPPORTED_DOCUMENT_MIME_TYPES = frozenset(
    {
        "application/msword",
        "application/pdf",
        "application/rtf",
        "application/vnd.ms-excel",
        (
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        (
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
        "text/csv",
        "text/plain",
    }
)

SUPPORTED_IMAGE_MIME_TYPES = frozenset(
    {
        "image/gif",
        "image/jpeg",
        "image/png",
        "image/webp",
    }
)

SUPPORTED_UPLOAD_MIME_TYPES = frozenset(
    SUPPORTED_DOCUMENT_MIME_TYPES | SUPPORTED_IMAGE_MIME_TYPES
)

VISIBILITY_PUBLIC = "public"
VISIBILITY_PRIVATE = "private"
VISIBILITY_INTERNAL = "internal"
VISIBILITY_CHOICES = frozenset(
    {
        VISIBILITY_PUBLIC,
        VISIBILITY_PRIVATE,
        VISIBILITY_INTERNAL,
    }
)

QR_PAYLOAD_VERSION = "1.0"
QR_VERIFICATION_PATH = "verify"
QR_DEFAULT_ERROR_CORRECTION = "M"

STATUS_CHOICE_CLASSES = (
    MembershipStatus,
    ApprovalStatus,
    FinanceStatus,
    PublicationStatus,
    DocumentStatus,
)

__all__ = [
    "ALLOWED_DOCUMENT_EXTENSIONS",
    "ALLOWED_IMAGE_EXTENSIONS",
    "ALLOWED_UPLOAD_EXTENSIONS",
    "ApprovalStatus",
    "BYTES_PER_MEGABYTE",
    "DEFAULT_MAX_IMAGE_UPLOAD_SIZE_BYTES",
    "DEFAULT_MAX_IMAGE_UPLOAD_SIZE_MB",
    "DEFAULT_MAX_UPLOAD_SIZE_BYTES",
    "DEFAULT_MAX_UPLOAD_SIZE_MB",
    "DEFAULT_PAGE_SIZE",
    "DocumentStatus",
    "FinanceStatus",
    "MAX_PAGE_SIZE",
    "MembershipStatus",
    "PublicationStatus",
    "QR_DEFAULT_ERROR_CORRECTION",
    "QR_PAYLOAD_VERSION",
    "QR_VERIFICATION_PATH",
    "STATUS_CHOICE_CLASSES",
    "SUPPORTED_DOCUMENT_MIME_TYPES",
    "SUPPORTED_IMAGE_MIME_TYPES",
    "SUPPORTED_UPLOAD_MIME_TYPES",
    "VISIBILITY_CHOICES",
    "VISIBILITY_INTERNAL",
    "VISIBILITY_PRIVATE",
    "VISIBILITY_PUBLIC",
]
