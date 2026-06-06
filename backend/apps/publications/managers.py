from __future__ import annotations

from django.db import models


class PublishedManager(models.Manager):
    """Return visible, non-deleted published publications."""

    def get_queryset(self):
        from .models import PublicationStatus

        return (
            super()
            .get_queryset()
            .filter(
                is_deleted=False,
                status=PublicationStatus.PUBLISHED,
            )
        )


class DraftManager(models.Manager):
    """Return visible, non-deleted draft publications."""

    def get_queryset(self):
        from .models import PublicationStatus

        return (
            super()
            .get_queryset()
            .filter(
                is_deleted=False,
                status=PublicationStatus.DRAFT,
            )
        )
