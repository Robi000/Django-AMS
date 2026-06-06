from .models import (
    AuditModel,
    SoftDeleteModel,
    TimeStampedModel,
    UUIDPrimaryKeyModel,
)


class UUIDTimeStampedMixin(UUIDPrimaryKeyModel, TimeStampedModel):
    """Abstract mixin combining UUID primary keys and timestamps."""

    class Meta:
        abstract = True


class AuditableMixin(AuditModel, TimeStampedModel):
    """Abstract mixin combining audit users and timestamps."""

    class Meta:
        abstract = True


class SoftDeleteMixin(SoftDeleteModel, TimeStampedModel):
    """Abstract mixin combining soft deletion and timestamps."""

    class Meta:
        abstract = True
