from __future__ import annotations


class DocumentAccessDenied(Exception):
    """Raised when a user cannot access a controlled document."""


class DocumentVersionImmutable(Exception):
    """Raised when immutable version history is modified."""
