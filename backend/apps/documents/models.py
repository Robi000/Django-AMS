from __future__ import annotations

import hashlib
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core.choices import ApprovalStatus, DocumentStatus
from apps.core.models import (
    SoftDeleteModel,
    TimeStampedModel,
    UUIDPrimaryKeyModel,
)
from apps.core.utils.files import document_version_upload_path
from apps.core.validators import (
    validate_document_extension,
    validate_file_extension,
    validate_file_size,
    validate_safe_upload_name,
)


class DocumentVisibilityLevel(models.TextChoices):
    """Access levels for governance-controlled documents."""

    PUBLIC = "public", "Public"
    MEMBERS_ONLY = "members_only", "Members Only"
    COMMITTEE_ONLY = "committee_only", "Committee Only"
    FINANCE_ONLY = "finance_only", "Finance Only"
    CUSTOM_RULE = "custom_rule", "Custom Rule"


class DocumentCategory(UUIDPrimaryKeyModel, TimeStampedModel):
    """Controlled category taxonomy for documents."""

    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "document category"
        verbose_name_plural = "document categories"

    def __str__(self) -> str:
        return self.name


class DocumentDepartmentTag(UUIDPrimaryKeyModel, TimeStampedModel):
    """Organizational function tag for documents."""

    name = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "document department tag"
        verbose_name_plural = "document department tags"

    def __str__(self) -> str:
        return self.name


class Document(
    UUIDPrimaryKeyModel,
    TimeStampedModel,
    SoftDeleteModel,
):
    """Logical document container; versions store the actual files."""

    document_number = models.CharField(
        max_length=32,
        unique=True,
        editable=False,
        db_index=True,
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.ForeignKey(
        DocumentCategory,
        on_delete=models.PROTECT,
        related_name="documents",
    )
    department_tags = models.ManyToManyField(
        DocumentDepartmentTag,
        blank=True,
        related_name="documents",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_documents",
    )
    status = models.CharField(
        max_length=16,
        choices=DocumentStatus.choices,
        default=DocumentStatus.DRAFT,
        db_index=True,
    )
    current_version = models.ForeignKey(
        "DocumentVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    requires_approval = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "document"
        verbose_name_plural = "documents"
        indexes = [
            models.Index(
                fields=["status", "is_deleted"],
                name="doc_status_deleted_idx",
            ),
            models.Index(fields=["owner", "status"], name="doc_owner_idx"),
            models.Index(
                fields=["category", "status"],
                name="doc_category_status_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.document_number} - {self.title}"

    def hard_delete(self, *args: Any, **kwargs: Any) -> None:
        """Prevent physical deletion so versions and audit history survive."""
        raise ValidationError("Documents may only be soft-deleted.")


class DocumentVersion(UUIDPrimaryKeyModel):
    """Immutable versioned file snapshot for a document."""

    IMMUTABLE_FIELDS = (
        "document_id",
        "version_number",
        "file",
        "file_name",
        "file_hash",
        "change_summary",
        "uploaded_by_id",
        "uploaded_at",
    )

    document = models.ForeignKey(
        Document,
        on_delete=models.PROTECT,
        related_name="versions",
    )
    version_number = models.PositiveIntegerField(db_index=True)
    file = models.FileField(
        upload_to=document_version_upload_path,
        validators=[
            validate_file_size,
            validate_safe_upload_name,
            validate_file_extension,
            validate_document_extension,
        ],
    )
    file_name = models.CharField(max_length=255)
    file_hash = models.CharField(max_length=64, blank=True, db_index=True)
    change_summary = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_document_versions",
    )
    uploaded_at = models.DateTimeField(default=timezone.now, db_index=True)
    is_active_version = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["document", "-version_number"]
        verbose_name = "document version"
        verbose_name_plural = "document versions"
        constraints = [
            models.UniqueConstraint(
                fields=["document", "version_number"],
                name="doc_version_number_uniq",
            ),
            models.UniqueConstraint(
                fields=["document"],
                condition=Q(is_active_version=True),
                name="doc_one_active_version",
            ),
        ]
        indexes = [
            models.Index(
                fields=["document", "version_number"],
                name="doc_version_doc_num_idx",
            ),
            models.Index(
                fields=["document", "is_active_version"],
                name="doc_version_active_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.document.document_number} v{self.version_number}"

    @staticmethod
    def calculate_hash(uploaded_file) -> str:
        """Calculate SHA-256 for an uploaded file without consuming it."""
        hasher = hashlib.sha256()
        position = (
            uploaded_file.tell() if hasattr(uploaded_file, "tell") else 0
        )
        for chunk in uploaded_file.chunks():
            hasher.update(chunk)
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(position)
        return hasher.hexdigest()

    def _validate_immutable_fields(self) -> None:
        """Prevent changes to version facts after creation.

        The active-version flag is intentionally excluded because uploading a
        new version deactivates the prior active record.
        """
        if not self.pk or self._state.adding:
            return

        previous = (
            type(self)
            .objects.only(*self.IMMUTABLE_FIELDS)
            .filter(pk=self.pk)
            .first()
        )
        if previous is None:
            return

        errors: dict[str, str] = {}
        for field_name in self.IMMUTABLE_FIELDS:
            if getattr(previous, field_name) != getattr(self, field_name):
                errors[field_name] = (
                    "Document versions are immutable after upload."
                )
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Persist while protecting immutable version metadata."""
        if self._state.adding:
            if self.file and not self.file_name:
                self.file_name = self.file.name
            if self.file and not self.file_hash:
                self.file_hash = self.calculate_hash(self.file)
        self._validate_immutable_fields()
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        """Prevent version deletion through model-level APIs."""
        raise ValidationError("Document versions are immutable.")


class DocumentAccessRule(UUIDPrimaryKeyModel, TimeStampedModel):
    """Security policy that defines who may view or download a document."""

    document = models.OneToOneField(
        Document,
        on_delete=models.CASCADE,
        related_name="access_rule",
    )
    visibility_level = models.CharField(
        max_length=24,
        choices=DocumentVisibilityLevel.choices,
        default=DocumentVisibilityLevel.COMMITTEE_ONLY,
        db_index=True,
    )
    allowed_membership_types = models.ManyToManyField(
        "members.MembershipType",
        blank=True,
        related_name="document_access_rules",
    )
    allowed_committee_positions = models.JSONField(default=list, blank=True)
    allow_download = models.BooleanField(default=True)
    allow_version_history = models.BooleanField(default=False)

    class Meta:
        ordering = ["document__document_number"]
        verbose_name = "document access rule"
        verbose_name_plural = "document access rules"
        indexes = [
            models.Index(
                fields=["visibility_level"],
                name="doc_access_visibility_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"Access rule for {self.document_id}"

    def clean(self) -> None:
        """Validate committee-position configuration."""
        super().clean()
        if not isinstance(self.allowed_committee_positions, list):
            raise ValidationError(
                {
                    "allowed_committee_positions": (
                        "Allowed committee positions must be a list."
                    )
                }
            )


class DocumentApprovalRecord(UUIDPrimaryKeyModel):
    """Document-to-approval-engine linkage and resolution snapshot."""

    document = models.ForeignKey(
        Document,
        on_delete=models.PROTECT,
        related_name="approval_records",
    )
    approval_request = models.ForeignKey(
        "approvals.ApprovalRequest",
        on_delete=models.PROTECT,
        related_name="document_records",
    )
    status = models.CharField(
        max_length=24,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        db_index=True,
    )
    approved_at = models.DateTimeField(null=True, blank=True, db_index=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_document_records",
    )

    class Meta:
        ordering = ["-approved_at", "-id"]
        verbose_name = "document approval record"
        verbose_name_plural = "document approval records"
        constraints = [
            models.UniqueConstraint(
                fields=["approval_request"],
                name="doc_approval_request_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["document", "status"],
                name="doc_approval_doc_status_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.document_id} - {self.status}"


class DocumentAuditLog(UUIDPrimaryKeyModel):
    """Append-only audit trail for document lifecycle and access events."""

    class Action(models.TextChoices):
        CREATED = "created", "Created"
        VERSION_UPLOADED = "version_uploaded", "Version Uploaded"
        METADATA_UPDATED = "metadata_updated", "Metadata Updated"
        DOWNLOADED = "downloaded", "Downloaded"
        SUBMITTED_FOR_APPROVAL = (
            "submitted_for_approval",
            "Submitted for Approval",
        )
        APPROVAL_REQUESTED = "approval_requested", "Approval Requested"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        ACCESS_RULE_UPDATED = "access_rule_updated", "Access Rule Updated"
        ACCESS_DENIED = "access_denied", "Access Denied"
        SOFT_DELETED = "soft_deleted", "Soft Deleted"

    document = models.ForeignKey(
        Document,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    version = models.ForeignKey(
        DocumentVersion,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=32, choices=Action.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="document_audit_events",
    )
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "document audit log"
        verbose_name_plural = "document audit logs"
        indexes = [
            models.Index(
                fields=["document", "timestamp"],
                name="doc_audit_document_idx",
            ),
            models.Index(
                fields=["action", "timestamp"],
                name="doc_audit_action_idx",
            ),
            models.Index(
                fields=["actor", "timestamp"],
                name="doc_audit_actor_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.action} at {self.timestamp.isoformat()}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Keep document audit entries append-only."""
        if self.pk and not self._state.adding:
            raise ValidationError("Document audit logs are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        """Prevent deletion through model-level APIs."""
        raise ValidationError("Document audit logs are immutable.")


class DocumentAccessLog(UUIDPrimaryKeyModel):
    """Append-only access audit for view/download/history checks."""

    class Action(models.TextChoices):
        VIEW = "view", "View"
        DOWNLOAD = "download", "Download"
        VERSION_HISTORY = "version_history", "Version History"

    class Status(models.TextChoices):
        SUCCESS = "success", "Success"
        DENIED = "denied", "Denied"

    document = models.ForeignKey(
        Document,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="access_logs",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="document_access_logs",
    )
    action = models.CharField(
        max_length=24,
        choices=Action.choices,
        db_index=True,
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        db_index=True,
    )

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "document access log"
        verbose_name_plural = "document access logs"
        indexes = [
            models.Index(
                fields=["document", "timestamp"],
                name="doc_access_log_doc_idx",
            ),
            models.Index(
                fields=["user", "timestamp"],
                name="doc_access_log_user_idx",
            ),
            models.Index(
                fields=["action", "status"],
                name="doc_access_log_action_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.action} {self.status} at {self.timestamp.isoformat()}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Keep access logs append-only."""
        if self.pk and not self._state.adding:
            raise ValidationError("Document access logs are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        """Prevent deletion through model-level APIs."""
        raise ValidationError("Document access logs are immutable.")
