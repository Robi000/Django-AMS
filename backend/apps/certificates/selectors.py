from __future__ import annotations

from .models import Certificate
from .permissions import can_manage_certificates


def certificate_queryset():
    """Return the optimized base queryset for certificate APIs."""
    return Certificate.objects.select_related(
        "user",
        "user__profile",
        "member",
        "issued_by",
        "issued_by__profile",
    ).all()


def certificates_visible_to_user(user):
    """Return certificates visible to the current API user."""
    queryset = certificate_queryset()
    if can_manage_certificates(user):
        return queryset
    if not getattr(user, "is_authenticated", False):
        return queryset.none()
    return queryset.filter(user=user)
