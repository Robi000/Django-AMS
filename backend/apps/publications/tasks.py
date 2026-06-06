from __future__ import annotations


def notify_publication_event(
    publication_id: str, event: str
) -> dict[str, str]:
    """Celery-ready placeholder for future publication notifications."""
    return {"publication_id": publication_id, "event": event}
