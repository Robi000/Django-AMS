from __future__ import annotations

from config.celery import app

from . import services


@app.task(name="jobs.close_expired_jobs")
def close_expired_jobs() -> int:
    """Celery-ready task that closes expired published jobs."""
    return services.close_expired_jobs()
