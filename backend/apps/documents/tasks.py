from __future__ import annotations

from config.celery import app


@app.task(name="documents.sync_document_approval_records")
def sync_document_approval_records() -> int:
    """Placeholder scheduled task for future approval-state reconciliation."""
    return 0
