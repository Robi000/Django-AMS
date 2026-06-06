from __future__ import annotations

from typing import Any

from apps.accounts.models import CommitteeProfile
from apps.core.utils.permissions import is_super_admin

from .models import Certificate


def has_active_committee_profile(user: Any) -> bool:
    """Return True when a user has an active executive committee profile."""
    if not getattr(user, "is_authenticated", False):
        return False
    return CommitteeProfile.objects.filter(user=user, is_active=True).exists()


def can_manage_certificates(user: Any) -> bool:
    """Return whether a user may issue or revoke certificates."""
    return is_super_admin(user) or has_active_committee_profile(user)


def can_view_certificate(user: Any, certificate: Certificate) -> bool:
    """Return whether a user may view a certificate record."""
    if can_manage_certificates(user):
        return True
    if not getattr(user, "is_authenticated", False):
        return False
    return certificate.user_id == user.id
