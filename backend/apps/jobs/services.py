from __future__ import annotations

from typing import Any

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.text import slugify

from .models import (
    JobApplicationClick,
    JobCategory,
    JobLocation,
    JobPost,
    JobStatus,
    JobVisibility,
)
from .permissions import can_manage_jobs
from .signals import (
    job_archived,
    job_closed,
    job_deadline_reached,
    job_published,
)


def _unique_slug(model, value: str, instance: Any | None = None) -> str:
    """Generate a stable unique slug for a model with a slug field."""
    base_slug = slugify(value)[:240] or "job"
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


def _require_job_governance(user) -> None:
    """Enforce active committee or super-admin authority."""
    if not can_manage_jobs(user):
        raise PermissionDenied(
            "Only executive committee users can manage jobs."
        )


def _request_ip(request) -> str | None:
    """Extract the client IP address from a request."""
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _request_user_agent(request) -> str:
    """Extract user-agent from a request."""
    return request.META.get("HTTP_USER_AGENT", "")


@transaction.atomic
def create_job_post(
    *,
    actor,
    title: str,
    organization_name: str,
    description: str,
    requirements: str = "",
    responsibilities: str = "",
    employment_type: str = "full_time",
    experience_level: str = "any",
    category: JobCategory | None = None,
    location: JobLocation | None = None,
    external_application_url: str = "",
    application_email: str = "",
    application_instructions: str = "",
    visibility: str = JobVisibility.PUBLIC,
    deadline=None,
) -> JobPost:
    """Create a committee-governed job draft."""
    _require_job_governance(actor)
    job = JobPost.objects.create(
        title=title,
        slug=_unique_slug(JobPost, title),
        organization_name=organization_name,
        description=description,
        requirements=requirements,
        responsibilities=responsibilities,
        employment_type=employment_type,
        experience_level=experience_level,
        category=category,
        location=location,
        external_application_url=external_application_url,
        application_email=application_email,
        application_instructions=application_instructions,
        visibility=visibility,
        deadline=deadline,
        created_by=actor,
        updated_by=actor,
    )
    return job


@transaction.atomic
def update_job_post(
    *,
    job: JobPost,
    actor,
    **fields,
) -> JobPost:
    """Update a non-archived job through committee governance."""
    _require_job_governance(actor)
    if job.status == JobStatus.ARCHIVED:
        raise ValidationError("Archived jobs cannot be edited.")

    if "title" in fields and fields["title"] and fields["title"] != job.title:
        job.title = fields.pop("title")
        job.slug = _unique_slug(JobPost, job.title, job)

    allowed_fields = {
        "organization_name",
        "description",
        "requirements",
        "responsibilities",
        "employment_type",
        "experience_level",
        "category",
        "location",
        "external_application_url",
        "application_email",
        "application_instructions",
        "visibility",
        "deadline",
    }
    for field, value in fields.items():
        if field in allowed_fields:
            setattr(job, field, value)

    job.updated_by = actor
    job.full_clean()
    job.save()
    return job


@transaction.atomic
def publish_job_post(*, job: JobPost, actor) -> JobPost:
    """Publish a draft or closed job post through committee governance."""
    _require_job_governance(actor)
    if job.status == JobStatus.ARCHIVED:
        raise ValidationError("Archived jobs cannot be published.")
    if job.deadline and job.deadline < timezone.now():
        raise ValidationError("Expired jobs cannot be published.")

    job.status = JobStatus.PUBLISHED
    job.published_at = job.published_at or timezone.now()
    job.closed_at = None
    job.archived_at = None
    job.published_by = actor
    job.updated_by = actor
    job.save(
        update_fields=[
            "status",
            "published_at",
            "closed_at",
            "archived_at",
            "published_by",
            "updated_by",
            "updated_at",
        ]
    )
    job_published.send(sender=JobPost, job=job, actor=actor)
    return job


@transaction.atomic
def close_job_post(
    *,
    job: JobPost,
    actor=None,
    reason: str = "",
    system: bool = False,
) -> JobPost:
    """Close a published job post."""
    if not system:
        _require_job_governance(actor)
    if job.status == JobStatus.ARCHIVED:
        raise ValidationError("Archived jobs cannot be closed.")
    if job.status == JobStatus.CLOSED:
        return job

    job.status = JobStatus.CLOSED
    job.closed_at = timezone.now()
    if actor is not None:
        job.updated_by = actor
    job.save(update_fields=["status", "closed_at", "updated_by", "updated_at"])
    job_closed.send(sender=JobPost, job=job, actor=actor, reason=reason)
    return job


@transaction.atomic
def archive_job_post(*, job: JobPost, actor, reason: str = "") -> JobPost:
    """Archive a job post through committee governance."""
    _require_job_governance(actor)
    if job.status == JobStatus.ARCHIVED:
        return job

    job.status = JobStatus.ARCHIVED
    job.archived_at = timezone.now()
    job.updated_by = actor
    job.save(
        update_fields=["status", "archived_at", "updated_by", "updated_at"]
    )
    job_archived.send(sender=JobPost, job=job, actor=actor, reason=reason)
    return job


@transaction.atomic
def record_job_click(
    *, job: JobPost, request=None, member=None
) -> JobApplicationClick:
    """Record a lightweight application click event and increment counter."""
    if job.status != JobStatus.PUBLISHED:
        raise ValidationError(
            "Only published jobs can track application clicks."
        )

    click = JobApplicationClick.objects.create(
        job_post=job,
        member=member,
        ip_address=_request_ip(request) if request else None,
        user_agent=_request_user_agent(request) if request else "",
    )
    JobPost.objects.filter(pk=job.pk).update(
        total_clicks=F("total_clicks") + 1
    )
    job.refresh_from_db(fields=["total_clicks"])
    return click


@transaction.atomic
def close_expired_jobs(reference_time=None) -> int:
    """Close published jobs whose deadline has passed."""
    now = reference_time or timezone.now()
    expired_jobs = list(
        JobPost.objects.select_for_update().filter(
            status=JobStatus.PUBLISHED,
            deadline__lt=now,
        )
    )
    for job in expired_jobs:
        close_job_post(
            job=job,
            system=True,
            reason="Job deadline reached.",
        )
        job_deadline_reached.send(sender=JobPost, job=job)
    return len(expired_jobs)
