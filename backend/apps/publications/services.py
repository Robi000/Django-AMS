from __future__ import annotations

import mimetypes
from typing import Any, Iterable

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.approvals.models import ApprovalRule
from apps.approvals.services import create_approval_request
from apps.core.choices import ApprovalStatus
from apps.core.utils.permissions import is_super_admin

from .models import (
    Publication,
    PublicationAttachment,
    PublicationCategory,
    PublicationReaction,
    PublicationReview,
    PublicationStatus,
    PublicationTag,
    PublicationVisibility,
    ReactionType,
    ReviewDecision,
)
from .permissions import (
    can_edit_publication,
    can_moderate_publication,
    is_publication_author,
)
from .signals import (
    publication_approved,
    publication_archived,
    publication_rejected,
    publication_revision_requested,
    publication_submitted,
)


def _unique_slug(model, value: str, instance: Any | None = None) -> str:
    """Generate a stable unique slug for a model with a slug field."""
    base_slug = slugify(value)[:240] or "publication"
    slug = base_slug
    suffix = 2
    queryset = model.objects.filter(slug=slug)
    if instance is not None and getattr(instance, "pk", None):
        queryset = queryset.exclude(pk=instance.pk)

    while queryset.exists():
        slug = f"{base_slug}-{suffix}"
        suffix += 1
        queryset = model.objects.filter(slug=slug)
        if instance is not None and getattr(instance, "pk", None):
            queryset = queryset.exclude(pk=instance.pk)
    return slug


def _author_member_for_user(user):
    """Return a user's active member profile when one exists."""
    return getattr(user, "member", None)


def _author_snapshot(user) -> tuple[str, str]:
    """Return immutable author display values for publication history."""
    name = user.get_full_name() if hasattr(user, "get_full_name") else ""
    return name or user.email, user.email


def _sync_tags(
    publication: Publication, tags: Iterable[PublicationTag]
) -> None:
    """Set publication tags without leaking M2M logic into callers."""
    publication.tags.set(tags)


def _create_attachments(
    *,
    publication: Publication,
    files: Iterable[Any],
    uploaded_by,
) -> list[PublicationAttachment]:
    """Persist uploaded publication attachments with metadata."""
    attachments = []
    for uploaded_file in files:
        mime_type = getattr(uploaded_file, "content_type", "") or (
            mimetypes.guess_type(uploaded_file.name)[0] or ""
        )
        attachments.append(
            PublicationAttachment.objects.create(
                publication=publication,
                file=uploaded_file,
                uploaded_by=uploaded_by,
                original_filename=uploaded_file.name,
                file_size=getattr(uploaded_file, "size", 0),
                mime_type=mime_type,
            )
        )
    return attachments


def ensure_publication_approval_rule():
    """Return the default three-of-five publication approval rule."""
    return ApprovalRule.objects.get_or_create(
        action_type=ApprovalRule.ActionType.PUBLICATION_REVIEW,
        is_active=True,
        defaults={
            "name": "Publication Approval Rule",
            "rule_type": ApprovalRule.RuleType.MAJORITY,
            "required_approvals": 3,
            "required_positions": [
                "president",
                "deputy_president",
                "secretary",
                "finance",
                "accountant",
            ],
        },
    )[0]


@transaction.atomic
def create_publication(
    *,
    author_user,
    title: str,
    abstract: str,
    content: str,
    category: PublicationCategory | None = None,
    tags: Iterable[PublicationTag] | None = None,
    visibility: str = PublicationVisibility.MEMBERS,
    allow_public_access: bool = False,
    attachments: Iterable[Any] | None = None,
) -> Publication:
    """Create a member-authored publication draft."""
    author_member = _author_member_for_user(author_user)
    if author_member is None and not is_super_admin(author_user):
        raise ValidationError("Only members can create publication drafts.")

    if allow_public_access:
        visibility = PublicationVisibility.PUBLIC

    author_name, author_email = _author_snapshot(author_user)
    publication = Publication.objects.create(
        title=title,
        slug=_unique_slug(Publication, title),
        abstract=abstract,
        content=content,
        category=category,
        author_user=author_user,
        author_member=author_member,
        author_name_snapshot=author_name,
        author_email_snapshot=author_email,
        visibility=visibility,
        allow_public_access=allow_public_access,
        created_by=author_user,
        updated_by=author_user,
    )
    _sync_tags(publication, tags or [])
    _create_attachments(
        publication=publication,
        files=attachments or [],
        uploaded_by=author_user,
    )
    return publication


@transaction.atomic
def update_draft_publication(
    *,
    publication: Publication,
    actor,
    title: str | None = None,
    abstract: str | None = None,
    content: str | None = None,
    category: PublicationCategory | None = None,
    tags: Iterable[PublicationTag] | None = None,
    visibility: str | None = None,
    allow_public_access: bool | None = None,
    attachments: Iterable[Any] | None = None,
) -> Publication:
    """Update editable draft or revision-requested publication content."""
    if not can_edit_publication(actor, publication):
        raise PermissionDenied("You cannot edit this publication.")

    if title is not None and title != publication.title:
        publication.title = title
        publication.slug = _unique_slug(Publication, title, publication)
    if abstract is not None:
        publication.abstract = abstract
    if content is not None:
        publication.content = content
    if category is not None:
        publication.category = category
    if visibility is not None:
        publication.visibility = visibility
    if allow_public_access is not None:
        publication.allow_public_access = allow_public_access
        if allow_public_access:
            publication.visibility = PublicationVisibility.PUBLIC

    if publication.revision_requested:
        publication.current_revision_number += 1
        publication.revision_requested = False

    publication.updated_by = actor
    publication.full_clean()
    publication.save()
    if tags is not None:
        _sync_tags(publication, tags)
    _create_attachments(
        publication=publication,
        files=attachments or [],
        uploaded_by=actor,
    )
    return publication


@transaction.atomic
def submit_publication(
    *,
    publication: Publication,
    submitted_by,
) -> Publication:
    """Submit a publication into committee governance approval."""
    if not (
        is_publication_author(submitted_by, publication)
        or is_super_admin(submitted_by)
    ):
        raise PermissionDenied("Only the author may submit this publication.")
    if publication.status not in {
        PublicationStatus.DRAFT,
        PublicationStatus.REVISION_REQUESTED,
    }:
        raise ValidationError(
            "Only drafts or requested revisions can be submitted."
        )
    if (
        publication.approval_request_id
        and publication.approval_request.status == ApprovalStatus.PENDING
    ):
        raise ValidationError(
            "This publication already has a pending approval."
        )

    now = timezone.now()
    rule = ensure_publication_approval_rule()
    approval_request = create_approval_request(
        target=publication,
        requested_by=submitted_by,
        action_type=ApprovalRule.ActionType.PUBLICATION_REVIEW,
        rule=rule,
    )
    publication.status = PublicationStatus.SUBMITTED
    publication.approval_status = ApprovalStatus.PENDING
    publication.approval_request = approval_request
    publication.submitted_at = now
    publication.committee_review_started_at = now
    publication.revision_requested = False
    publication.updated_by = submitted_by
    publication.save(
        update_fields=[
            "status",
            "approval_status",
            "approval_request",
            "submitted_at",
            "committee_review_started_at",
            "revision_requested",
            "updated_by",
            "updated_at",
        ]
    )
    publication_submitted.send(
        sender=Publication,
        publication=publication,
        actor=submitted_by,
    )
    return publication


@transaction.atomic
def request_revision(
    *,
    publication: Publication,
    reviewer,
    notes: str,
) -> PublicationReview:
    """Record committee revision request as moderation history."""
    if not can_moderate_publication(reviewer):
        raise PermissionDenied("Only committee members can request revisions.")
    if publication.status not in {
        PublicationStatus.SUBMITTED,
        PublicationStatus.UNDER_REVIEW,
        PublicationStatus.REVISION_REQUESTED,
    }:
        raise ValidationError("This publication is not under review.")

    publication.status = PublicationStatus.REVISION_REQUESTED
    publication.revision_requested = True
    publication.revision_notes = notes
    publication.final_reviewed_at = timezone.now()
    publication.updated_by = reviewer
    publication.save(
        update_fields=[
            "status",
            "revision_requested",
            "revision_notes",
            "final_reviewed_at",
            "updated_by",
            "updated_at",
        ]
    )
    review = PublicationReview.objects.create(
        publication=publication,
        reviewer=reviewer,
        decision=ReviewDecision.REVISION_REQUESTED,
        comments=notes,
        revision_required=True,
    )
    publication_revision_requested.send(
        sender=Publication,
        publication=publication,
        actor=reviewer,
    )
    return review


@transaction.atomic
def publish_publication(
    *,
    publication: Publication,
    approved_by=None,
    approval_request=None,
    reason: str = "",
) -> Publication:
    """Publish a publication after approval engine resolution."""
    request = approval_request or publication.approval_request
    vote_count = (
        request.votes.filter(decision="approve").count() if request else 0
    )
    publication.status = PublicationStatus.PUBLISHED
    publication.approval_status = ApprovalStatus.APPROVED
    publication.published_at = publication.published_at or timezone.now()
    publication.final_reviewed_at = timezone.now()
    publication.committee_vote_count = vote_count
    publication.updated_by = approved_by
    publication.save(
        update_fields=[
            "status",
            "approval_status",
            "published_at",
            "final_reviewed_at",
            "committee_vote_count",
            "updated_by",
            "updated_at",
        ]
    )
    PublicationReview.objects.create(
        publication=publication,
        reviewer=approved_by,
        decision=ReviewDecision.APPROVED_NOTE,
        comments=reason,
    )
    publication_approved.send(
        sender=Publication,
        publication=publication,
        actor=approved_by,
    )
    return publication


@transaction.atomic
def reject_publication(
    *,
    publication: Publication,
    rejected_by=None,
    approval_request=None,
    reason: str = "",
) -> Publication:
    """Reject a publication after approval engine resolution."""
    request = approval_request or publication.approval_request
    vote_count = (
        request.votes.filter(decision="reject").count() if request else 0
    )
    publication.status = PublicationStatus.REJECTED
    publication.approval_status = ApprovalStatus.REJECTED
    publication.final_reviewed_at = timezone.now()
    publication.committee_vote_count = vote_count
    publication.updated_by = rejected_by
    publication.save(
        update_fields=[
            "status",
            "approval_status",
            "final_reviewed_at",
            "committee_vote_count",
            "updated_by",
            "updated_at",
        ]
    )
    PublicationReview.objects.create(
        publication=publication,
        reviewer=rejected_by,
        decision=ReviewDecision.REJECTED_NOTE,
        comments=reason,
    )
    publication_rejected.send(
        sender=Publication,
        publication=publication,
        actor=rejected_by,
    )
    return publication


@transaction.atomic
def archive_publication(
    *,
    publication: Publication,
    actor,
    reason: str = "",
) -> Publication:
    """Archive a publication through committee moderation."""
    if not can_moderate_publication(actor):
        raise PermissionDenied(
            "Only committee members can archive publications."
        )
    if publication.status == PublicationStatus.ARCHIVED:
        return publication

    publication.status = PublicationStatus.ARCHIVED
    publication.archived_at = timezone.now()
    publication.updated_by = actor
    publication.save(
        update_fields=["status", "archived_at", "updated_by", "updated_at"]
    )
    PublicationReview.objects.create(
        publication=publication,
        reviewer=actor,
        decision=ReviewDecision.ARCHIVED_NOTE,
        comments=reason,
    )
    publication_archived.send(
        sender=Publication,
        publication=publication,
        actor=actor,
    )
    return publication


@transaction.atomic
def react_to_publication(
    *,
    publication: Publication,
    member,
    reaction_type: str = ReactionType.USEFUL,
) -> PublicationReaction:
    """Create or update one member reaction to a published publication."""
    if publication.status != PublicationStatus.PUBLISHED:
        raise ValidationError(
            "Only published publications can receive reactions."
        )
    if member is None:
        raise ValidationError("Only members can react to publications.")

    reaction, _created = PublicationReaction.objects.update_or_create(
        publication=publication,
        member=member,
        defaults={"reaction_type": reaction_type},
    )
    return reaction


def approval_progress(publication: Publication) -> dict[str, int | str | None]:
    """Return publication approval progress for API responses."""
    approval_request = publication.approval_request
    if approval_request is None:
        return {
            "status": publication.approval_status,
            "approve": 0,
            "reject": 0,
            "abstain": 0,
            "required": 3,
        }

    from apps.approvals.services import approval_vote_counts

    counts = approval_vote_counts(approval_request)
    return {"status": approval_request.status, **counts}
