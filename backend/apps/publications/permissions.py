from __future__ import annotations

from typing import Any

from apps.core.utils.permissions import is_committee_member, is_super_admin

from .models import Publication, PublicationStatus


def is_publication_author(user: Any, publication: Publication) -> bool:
    """Return whether a user is the retained author identity."""
    return bool(
        user
        and getattr(user, "is_authenticated", False)
        and publication.author_user_id == getattr(user, "id", None)
    )


def can_view_publication(user: Any, publication: Publication) -> bool:
    """Return whether a user may view a publication."""
    if publication.is_publicly_visible:
        return True
    if not getattr(user, "is_authenticated", False):
        return False
    if is_super_admin(user) or is_committee_member(user):
        return True
    if is_publication_author(user, publication):
        return True
    return publication.status == PublicationStatus.PUBLISHED


def can_edit_publication(user: Any, publication: Publication) -> bool:
    """Return whether a user may edit publication content."""
    if is_super_admin(user):
        return True
    if not is_publication_author(user, publication):
        return False
    return publication.status in {
        PublicationStatus.DRAFT,
        PublicationStatus.REVISION_REQUESTED,
    }


def can_moderate_publication(user: Any) -> bool:
    """Return whether a user may perform committee moderation actions."""
    return is_super_admin(user) or is_committee_member(user)
