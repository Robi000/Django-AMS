from __future__ import annotations

from django.db import models


class PublishedJobManager(models.Manager):
    """Return published, non-deleted jobs."""

    def get_queryset(self):
        from .models import JobStatus

        return (
            super()
            .get_queryset()
            .filter(is_deleted=False, status=JobStatus.PUBLISHED)
        )


class DraftJobManager(models.Manager):
    """Return draft, non-deleted jobs."""

    def get_queryset(self):
        from .models import JobStatus

        return (
            super()
            .get_queryset()
            .filter(is_deleted=False, status=JobStatus.DRAFT)
        )
