from __future__ import annotations

from django.db.models import Q

from apps.core.utils.permissions import is_committee_member, is_super_admin

from .models import Publication, PublicationStatus


def publication_queryset():
    """Return optimized base queryset for publication APIs."""
    return (
        Publication.objects.select_related(
            "category",
            "author_user",
            "author_user__profile",
            "author_member",
            "approval_request",
            "approval_request__rule",
            "approval_request__outcome",
        )
        .prefetch_related(
            "tags",
            "attachments",
            "reviews",
            "reactions",
        )
        .all()
    )


def visible_publications_for_user(user):
    """Return publications visible to a user or anonymous visitor."""
    queryset = publication_queryset()
    if not getattr(user, "is_authenticated", False):
        return queryset.filter(
            status=PublicationStatus.PUBLISHED,
            allow_public_access=True,
        )
    if is_super_admin(user) or is_committee_member(user):
        return queryset
    return queryset.filter(
        Q(status=PublicationStatus.PUBLISHED)
        | Q(author_user=user)
        | Q(
            status=PublicationStatus.PUBLISHED,
            allow_public_access=True,
        )
    ).distinct()
