from __future__ import annotations

import uuid
from typing import Any

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import (
    AuditModel,
    SoftDeleteModel,
    TimeStampedModel,
    UUIDPrimaryKeyModel,
)

from .managers import DraftJobManager, PublishedJobManager


class JobStatus(models.TextChoices):
    """Lifecycle states for governed job posts."""

    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"
    CLOSED = "closed", "Closed"
    ARCHIVED = "archived", "Archived"


class JobVisibility(models.TextChoices):
    """Audience visibility for published job posts."""

    PUBLIC = "public", "Public"
    MEMBERS = "members", "Members"
    COMMITTEE = "committee", "Committee"


class EmploymentType(models.TextChoices):
    """Employment type values for job posts."""

    FULL_TIME = "full_time", "Full Time"
    PART_TIME = "part_time", "Part Time"
    CONTRACT = "contract", "Contract"
    INTERNSHIP = "internship", "Internship"
    VOLUNTEER = "volunteer", "Volunteer"
    CONSULTANCY = "consultancy", "Consultancy"


class ExperienceLevel(models.TextChoices):
    """Experience level values for job posts."""

    ENTRY = "entry", "Entry"
    MID = "mid", "Mid"
    SENIOR = "senior", "Senior"
    LEAD = "lead", "Lead"
    ANY = "any", "Any"


class JobCategory(UUIDPrimaryKeyModel, TimeStampedModel):
    """Controlled taxonomy for association job posts."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "job category"
        verbose_name_plural = "job categories"

    def __str__(self) -> str:
        return self.name


class JobLocation(UUIDPrimaryKeyModel, TimeStampedModel):
    """Location metadata for job posts."""

    country = models.CharField(max_length=100, db_index=True)
    region = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True, db_index=True)
    remote_allowed = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["country", "city"]
        indexes = [
            models.Index(fields=["country"], name="jobs_location_country_idx"),
            models.Index(fields=["city"], name="jobs_location_city_idx"),
        ]

    def __str__(self) -> str:
        location = ", ".join(
            part for part in [self.city, self.region, self.country] if part
        )
        if self.remote_allowed:
            return f"{location} (Remote allowed)" if location else "Remote"
        return location or "Unspecified"


class JobPost(
    UUIDPrimaryKeyModel,
    TimeStampedModel,
    SoftDeleteModel,
    AuditModel,
):
    """Committee-governed professional opportunity listing."""

    public_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
    )
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, db_index=True)
    organization_name = models.CharField(max_length=255)
    description = models.TextField()
    requirements = models.TextField(blank=True)
    responsibilities = models.TextField(blank=True)
    employment_type = models.CharField(
        max_length=24,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
        db_index=True,
    )
    experience_level = models.CharField(
        max_length=16,
        choices=ExperienceLevel.choices,
        default=ExperienceLevel.ANY,
        db_index=True,
    )
    category = models.ForeignKey(
        JobCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
    )
    location = models.ForeignKey(
        JobLocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
    )
    external_application_url = models.URLField(blank=True)
    application_email = models.EmailField(blank=True)
    application_instructions = models.TextField(blank=True)
    status = models.CharField(
        max_length=16,
        choices=JobStatus.choices,
        default=JobStatus.DRAFT,
        db_index=True,
    )
    visibility = models.CharField(
        max_length=16,
        choices=JobVisibility.choices,
        default=JobVisibility.PUBLIC,
        db_index=True,
    )
    deadline = models.DateTimeField(null=True, blank=True, db_index=True)
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)
    closed_at = models.DateTimeField(null=True, blank=True, db_index=True)
    archived_at = models.DateTimeField(null=True, blank=True, db_index=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="published_job_posts",
    )
    total_clicks = models.PositiveIntegerField(default=0)

    published = PublishedJobManager()
    drafts = DraftJobManager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "job post"
        verbose_name_plural = "job posts"
        indexes = [
            models.Index(
                fields=["status", "visibility"], name="job_status_vis_idx"
            ),
            models.Index(fields=["deadline"], name="job_deadline_idx"),
            models.Index(fields=["published_at"], name="job_published_idx"),
            models.Index(fields=["total_clicks"], name="job_clicks_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.title} at {self.organization_name}"

    @property
    def is_expired(self) -> bool:
        """Return whether the published job is past its deadline."""
        return bool(self.deadline and self.deadline < timezone.now())


class JobApplicationClick(UUIDPrimaryKeyModel):
    """Lightweight engagement event for application-link clicks."""

    job_post = models.ForeignKey(
        JobPost,
        on_delete=models.CASCADE,
        related_name="application_clicks",
    )
    member = models.ForeignKey(
        "members.Member",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="job_application_clicks",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    clicked_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-clicked_at"]
        indexes = [
            models.Index(
                fields=["job_post", "clicked_at"],
                name="job_click_post_time_idx",
            ),
            models.Index(
                fields=["member", "clicked_at"], name="job_click_member_idx"
            ),
        ]

    def __str__(self) -> str:
        return f"Click on {self.job_post_id} at {self.clicked_at.isoformat()}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Keep click events append-only."""
        if self.pk and not self._state.adding:
            from django.core.exceptions import ValidationError

            raise ValidationError(
                "Job application click events are immutable."
            )
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        from django.core.exceptions import ValidationError

        raise ValidationError("Job application click events are immutable.")
