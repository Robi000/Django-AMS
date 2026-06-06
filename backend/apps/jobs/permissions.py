from __future__ import annotations

from typing import Any

from apps.accounts.models import CommitteeProfile
from apps.core.utils.permissions import is_super_admin

from .models import JobPost, JobStatus, JobVisibility


def has_active_committee_profile(user: Any) -> bool:
    """Return True when a user has an active executive committee profile."""
    if not getattr(user, "is_authenticated", False):
        return False
    return CommitteeProfile.objects.filter(user=user, is_active=True).exists()


def can_manage_jobs(user: Any) -> bool:
    """Return whether a user can manage governed job posts."""
    return is_super_admin(user) or has_active_committee_profile(user)


def can_view_job(user: Any, job: JobPost) -> bool:
    """Return whether a user may view a job post."""
    if can_manage_jobs(user):
        return True
    if job.status != JobStatus.PUBLISHED:
        return False
    if job.visibility == JobVisibility.PUBLIC:
        return True
    if job.visibility == JobVisibility.MEMBERS:
        return bool(getattr(user, "is_authenticated", False))
    return False
