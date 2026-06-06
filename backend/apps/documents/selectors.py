from __future__ import annotations

from .models import Document


class DocumentSelectors:
    """Read-optimized document query helpers."""

    @staticmethod
    def base_queryset():
        """Return optimized document queryset for API reads."""
        return (
            Document.objects.select_related(
                "category",
                "owner",
                "owner__profile",
                "current_version",
                "access_rule",
            )
            .prefetch_related(
                "department_tags",
                "versions",
                "access_rule__allowed_membership_types",
            )
            .all()
        )

    @classmethod
    def get_document_with_versions(cls, document_id):
        """Return one document with versions and access metadata loaded."""
        return cls.base_queryset().get(pk=document_id)

    @classmethod
    def get_accessible_documents(cls, user):
        """Return documents broadly visible to the given user."""
        from apps.documents.services import VisibilityService

        return VisibilityService.get_visible_documents(user)

    @classmethod
    def get_latest_documents(cls, limit: int = 20):
        """Return recently created non-deleted documents."""
        return cls.base_queryset().filter(is_deleted=False)[:limit]

    @classmethod
    def get_documents_by_category(cls, category):
        """Return non-deleted documents for one category."""
        return cls.base_queryset().filter(
            is_deleted=False,
            category=category,
        )
