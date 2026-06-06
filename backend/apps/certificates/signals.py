from __future__ import annotations

from django.dispatch import Signal, receiver

certificate_issued = Signal()
certificate_revoked = Signal()


@receiver(certificate_issued)
def handle_certificate_issued(sender, certificate, actor=None, **kwargs):
    """Placeholder for future notification/audit integrations."""
    return None


@receiver(certificate_revoked)
def handle_certificate_revoked(sender, certificate, actor=None, **kwargs):
    """Placeholder for future notification/audit integrations."""
    return None
