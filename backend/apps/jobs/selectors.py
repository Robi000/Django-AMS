from __future__ import annotations

from django.db.models import Q

from .models import JobPost, JobStatus, JobVisibility
from .permissions import can_manage_jobs


def job_queryset():
    """Return optimized base queryset for job APIs."""
    return JobPost.objects.select_related(
        "category",
        "location",
        "created_by",
        "created_by__profile",
        "updated_by",
        "updated_by__profile",
        "published_by",
        "published_by__profile",
    ).all()


def visible_jobs_for_user(user):
    """Return jobs visible to a user or anonymous visitor."""
    queryset = job_queryset()
    if can_manage_jobs(user):
        return queryset
    if not getattr(user, "is_authenticated", False):
        return queryset.filter(
            status=JobStatus.PUBLISHED,
            visibility=JobVisibility.PUBLIC,
        )
    return queryset.filter(
        Q(status=JobStatus.PUBLISHED, visibility=JobVisibility.PUBLIC)
        | Q(status=JobStatus.PUBLISHED, visibility=JobVisibility.MEMBERS)
    ).distinct()
