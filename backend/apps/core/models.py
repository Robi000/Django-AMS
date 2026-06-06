from __future__ import annotations

import uuid
from typing import Any

from django.conf import settings
from django.db import models
from django.utils import timezone

from .managers import ActiveManager, SoftDeleteManager


class UUIDPrimaryKeyModel(models.Model):
    """Abstract model that provides a UUID primary key."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    class Meta:
        abstract = True


class TimeStampedModel(models.Model):
    """Abstract model that tracks creation and update timestamps."""

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        db_index=True,
    )

    class Meta:
        abstract = True


class SoftDeleteModel(models.Model):
    """Abstract model that provides logical deletion semantics."""

    is_deleted = models.BooleanField(
        default=False,
        db_index=True,
    )
    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
    )

    objects = ActiveManager()
    all_objects = SoftDeleteManager()

    class Meta:
        abstract = True

    def delete(
        self,
        using: str | None = None,
        keep_parents: bool = False,
    ) -> tuple[int, dict[str, int]] | None:
        """Soft-delete the record when Django calls delete()."""
        return self.soft_delete()

    def soft_delete(self) -> tuple[int, dict[str, int]] | None:
        """Mark the record as deleted without removing the row."""
        if self.is_deleted:
            return None

        self.is_deleted = True
        self.deleted_at = timezone.now()
        update_fields = ["is_deleted", "deleted_at"]
        if hasattr(self, "updated_at"):
            update_fields.append("updated_at")

        self.save(update_fields=update_fields)
        return 1, {self._meta.label: 1}

    def restore(self) -> None:
        """Restore a logically deleted record."""
        if not self.is_deleted:
            return

        self.is_deleted = False
        self.deleted_at = None
        update_fields = ["is_deleted", "deleted_at"]
        if hasattr(self, "updated_at"):
            update_fields.append("updated_at")

        self.save(update_fields=update_fields)

    def hard_delete(
        self,
        using: str | None = None,
        keep_parents: bool = False,
    ) -> tuple[int, dict[str, int]]:
        """Physically delete the record from the database."""
        return super().delete(using=using, keep_parents=keep_parents)


class AuditModel(models.Model):
    """Abstract model that tracks the user responsible for changes."""

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_%(app_label)s_%(class)s_set",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_%(app_label)s_%(class)s_set",
    )

    class Meta:
        abstract = True

    def set_audit_user(self, user: Any) -> None:
        """Set audit fields defensively from an authenticated user."""
        if not getattr(user, "is_authenticated", False):
            return

        if self._state.adding and self.created_by_id is None:
            self.created_by = user
        self.updated_by = user
