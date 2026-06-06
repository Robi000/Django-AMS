from __future__ import annotations

from django.db.models import Q

from apps.core.choices import DocumentStatus
from apps.documents.models import Document, DocumentVisibilityLevel
from apps.documents.permissions import active_member, can_manage_documents


class VisibilityService:
    """Role-based visible-document selector."""

    @staticmethod
    def base_queryset():
        """Return optimized document queryset for visibility filtering."""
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
            .filter(is_deleted=False)
        )

    @classmethod
    def get_visible_documents(cls, user):
        """Return documents visible to a user without exposing raw files."""
        queryset = cls.base_queryset()
        if can_manage_documents(user):
            return queryset

        public_filter = Q(
            status=DocumentStatus.APPROVED,
            access_rule__visibility_level=DocumentVisibilityLevel.PUBLIC,
        )
        if not getattr(user, "is_authenticated", False):
            return queryset.filter(public_filter).distinct()

        owned_filter = Q(owner=user)
        member = active_member(user)
        if member is None:
            return queryset.filter(public_filter | owned_filter).distinct()

        member_filter = Q(
            status=DocumentStatus.APPROVED,
            access_rule__visibility_level=DocumentVisibilityLevel.MEMBERS_ONLY,
        )
        custom_filter = (
            Q(status=DocumentStatus.APPROVED)
            & Q(
                access_rule__visibility_level=(
                    DocumentVisibilityLevel.CUSTOM_RULE
                )
            )
            & Q(access_rule__allowed_membership_types=member.membership_type)
        )
        return queryset.filter(
            public_filter | owned_filter | member_filter | custom_filter
        ).distinct()
