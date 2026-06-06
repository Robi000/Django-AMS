from __future__ import annotations

from django.dispatch import Signal, receiver

job_published = Signal()
job_closed = Signal()
job_archived = Signal()
job_deadline_reached = Signal()


@receiver(job_published)
@receiver(job_closed)
@receiver(job_archived)
@receiver(job_deadline_reached)
def job_event_placeholder(sender, **kwargs) -> None:
    """Placeholder hook for future notifications, analytics, and audit logs."""
    return None
