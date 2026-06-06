from __future__ import annotations

import uuid
from typing import Any

from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.choices import ApprovalStatus
from apps.core.models import (
    AuditModel,
    SoftDeleteModel,
    TimeStampedModel,
    UUIDPrimaryKeyModel,
)
from apps.core.utils.files import publication_attachment_upload_path
from apps.core.validators import (
    validate_document_extension,
    validate_file_extension,
    validate_file_size,
    validate_safe_upload_name,
)

from .managers import DraftManager, PublishedManager


class PublicationStatus(models.TextChoices):
    """Governed publication lifecycle states."""

    DRAFT = "draft", "Draft"
    SUBMITTED = "submitted", "Submitted"
    UNDER_REVIEW = "under_review", "Under Review"
    REVISION_REQUESTED = "revision_requested", "Revision Requested"
    PUBLISHED = "published", "Published"
    REJECTED = "rejected", "Rejected"
    ARCHIVED = "archived", "Archived"


class PublicationVisibility(models.TextChoices):
    """Audience controls for governed publications."""

    PUBLIC = "public", "Public"
    MEMBERS = "members", "Members"
    COMMITTEE = "committee", "Committee"
    PRIVATE = "private", "Private"


class ReactionType(models.TextChoices):
    """Supported professional publication reactions."""

    USEFUL = "useful", "Useful"
    INSIGHTFUL = "insightful", "Insightful"
    RELEVANT = "relevant", "Relevant"


class ReviewDecision(models.TextChoices):
    """Publication review-note decisions."""

    COMMENT = "comment", "Comment"
    REVISION_REQUESTED = "revision_requested", "Revision Requested"
    APPROVED_NOTE = "approved_note", "Approved Note"
    REJECTED_NOTE = "rejected_note", "Rejected Note"
    ARCHIVED_NOTE = "archived_note", "Archived Note"


class PublicationCategory(UUIDPrimaryKeyModel, TimeStampedModel):
    """Controlled category taxonomy for publications."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "publication category"
        verbose_name_plural = "publication categories"

    def __str__(self) -> str:
        return self.name


class PublicationTag(UUIDPrimaryKeyModel, TimeStampedModel):
    """Reusable tag taxonomy for publication discovery."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "publication tag"
        verbose_name_plural = "publication tags"

    def __str__(self) -> str:
        return self.name


class Publication(
    UUIDPrimaryKeyModel,
    TimeStampedModel,
    SoftDeleteModel,
    AuditModel,
):
    """Committee-governed association publication."""

    public_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
    )
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, db_index=True)
    abstract = models.TextField()
    content = models.TextField()
    category = models.ForeignKey(
        PublicationCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publications",
    )
    tags = models.ManyToManyField(
        PublicationTag,
        blank=True,
        related_name="publications",
    )
    author_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="authored_publications",
    )
    author_member = models.ForeignKey(
        "members.Member",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publications",
    )
    author_name_snapshot = models.CharField(max_length=255)
    author_email_snapshot = models.EmailField(blank=True)
    status = models.CharField(
        max_length=32,
        choices=PublicationStatus.choices,
        default=PublicationStatus.DRAFT,
        db_index=True,
    )
    approval_status = models.CharField(
        max_length=24,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        db_index=True,
    )
    approval_request = models.ForeignKey(
        "approvals.ApprovalRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publication_records",
    )
    approval_requests = GenericRelation(
        "approvals.ApprovalRequest",
        content_type_field="content_type",
        object_id_field="object_id",
        related_query_name="publications",
    )
    committee_vote_count = models.PositiveSmallIntegerField(default=0)
    committee_review_started_at = models.DateTimeField(null=True, blank=True)
    final_reviewed_at = models.DateTimeField(null=True, blank=True)
    visibility = models.CharField(
        max_length=16,
        choices=PublicationVisibility.choices,
        default=PublicationVisibility.MEMBERS,
        db_index=True,
    )
    allow_public_access = models.BooleanField(default=False, db_index=True)
    revision_requested = models.BooleanField(default=False, db_index=True)
    revision_notes = models.TextField(blank=True)
    current_revision_number = models.PositiveIntegerField(default=1)
    submitted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)
    archived_at = models.DateTimeField(null=True, blank=True, db_index=True)

    published = PublishedManager()
    drafts = DraftManager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "publication"
        verbose_name_plural = "publications"
        indexes = [
            models.Index(
                fields=["status", "visibility"], name="pub_status_vis_idx"
            ),
            models.Index(fields=["published_at"], name="pub_published_at_idx"),
            models.Index(
                fields=["author_user", "status"], name="pub_author_status_idx"
            ),
        ]

    def __str__(self) -> str:
        return self.title

    @property
    def is_publicly_visible(self) -> bool:
        """Return whether anonymous users may read this publication."""
        return (
            self.status == PublicationStatus.PUBLISHED
            and self.allow_public_access
        )

    def clean(self) -> None:
        """Validate visibility consistency."""
        super().clean()
        if (
            self.allow_public_access
            and self.visibility != PublicationVisibility.PUBLIC
        ):
            raise ValidationError(
                {
                    "allow_public_access": (
                        "Public access requires public visibility."
                    )
                }
            )


class PublicationAttachment(UUIDPrimaryKeyModel, TimeStampedModel):
    """File attachment retained with publication history."""

    publication = models.ForeignKey(
        Publication,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    file = models.FileField(
        upload_to=publication_attachment_upload_path,
        validators=[
            validate_file_size,
            validate_safe_upload_name,
            validate_file_extension,
            validate_document_extension,
        ],
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_publication_attachments",
    )
    uploaded_at = models.DateTimeField(default=timezone.now, db_index=True)
    original_filename = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveBigIntegerField(default=0)
    mime_type = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(
                fields=["publication", "uploaded_at"],
                name="pub_attach_pub_time_idx",
            ),
        ]

    def __str__(self) -> str:
        return self.original_filename

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Capture immutable source-file metadata on first save."""
        if self._state.adding and self.file:
            self.original_filename = self.original_filename or self.file.name
            self.file_size = self.file_size or getattr(self.file, "size", 0)
        super().save(*args, **kwargs)


class PublicationReaction(UUIDPrimaryKeyModel):
    """One professional reaction from one member to one publication."""

    publication = models.ForeignKey(
        Publication,
        on_delete=models.CASCADE,
        related_name="reactions",
    )
    member = models.ForeignKey(
        "members.Member",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publication_reactions",
    )
    reaction_type = models.CharField(
        max_length=16,
        choices=ReactionType.choices,
        default=ReactionType.USEFUL,
    )
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["publication", "member"],
                name="pub_reaction_member_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["publication", "reaction_type"],
                name="pub_reaction_type_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.reaction_type} on {self.publication_id}"


class PublicationReview(UUIDPrimaryKeyModel):
    """Moderation and revision-note history separate from approval votes."""

    publication = models.ForeignKey(
        Publication,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publication_reviews",
    )
    decision = models.CharField(
        max_length=32,
        choices=ReviewDecision.choices,
        default=ReviewDecision.COMMENT,
        db_index=True,
    )
    comments = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(default=timezone.now, db_index=True)
    revision_required = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["-reviewed_at"]
        indexes = [
            models.Index(
                fields=["publication", "reviewed_at"],
                name="pub_review_pub_time_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.decision} for {self.publication_id}"
