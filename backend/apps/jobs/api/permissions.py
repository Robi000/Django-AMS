from __future__ import annotations

from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.jobs.permissions import can_manage_jobs, can_view_job


class JobPostPermission(BasePermission):
    """Allow public reads/clicks and committee-only management."""

    def has_permission(self, request, view) -> bool:
        action = getattr(view, "action", "")
        if request.method in SAFE_METHODS:
            return True
        if action == "track_click":
            return True
        return can_manage_jobs(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        action = getattr(view, "action", "")
        if request.method in SAFE_METHODS or action == "track_click":
            return can_view_job(request.user, obj)
        return can_manage_jobs(request.user)


class JobTaxonomyPermission(BasePermission):
    """Allow taxonomy reads broadly and writes to committee users."""

    def has_permission(self, request, view) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return can_manage_jobs(request.user)
