from __future__ import annotations

from typing import Any

from django.db import models
from django.utils import timezone


class SoftDeleteQuerySet(models.QuerySet):
    """QuerySet with bulk-safe soft-delete operations."""

    def active(self) -> "SoftDeleteQuerySet":
        """Return records that are not logically deleted."""
        return self.filter(is_deleted=False)

    def deleted(self) -> "SoftDeleteQuerySet":
        """Return records that have been logically deleted."""
        return self.filter(is_deleted=True)

    def delete(self) -> tuple[int, dict[str, int]]:
        """Soft-delete records in bulk instead of removing rows."""
        update_values = {
            "is_deleted": True,
            "deleted_at": timezone.now(),
        }
        if hasattr(self.model, "updated_at"):
            update_values["updated_at"] = timezone.now()

        updated = self.update(**update_values)
        return updated, {self.model._meta.label: updated}

    def hard_delete(self) -> tuple[int, dict[str, int]]:
        """Physically delete records from the database."""
        return super().delete()

    def restore(self) -> int:
        """Restore soft-deleted records in bulk."""
        update_values = {
            "is_deleted": False,
            "deleted_at": None,
        }
        if hasattr(self.model, "updated_at"):
            update_values["updated_at"] = timezone.now()

        return self.update(**update_values)


class SoftDeleteManager(models.Manager.from_queryset(SoftDeleteQuerySet)):
    """Manager that returns all rows, including deleted records."""

    def get_queryset(self) -> SoftDeleteQuerySet:
        return super().get_queryset()


class ActiveManager(SoftDeleteManager):
    """Default manager that hides logically deleted records."""

    def get_queryset(self) -> SoftDeleteQuerySet:
        return super().get_queryset().active()

    def deleted(self) -> SoftDeleteQuerySet:
        """Expose deleted records explicitly when needed."""
        return self.model.all_objects.deleted()

    def hard_delete(
        self, *args: Any, **kwargs: Any
    ) -> tuple[int, dict[str, int]]:
        """Prevent accidental bulk hard deletes through the active manager."""
        return self.get_queryset().hard_delete(*args, **kwargs)
