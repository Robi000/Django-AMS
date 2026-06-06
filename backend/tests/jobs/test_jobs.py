from __future__ import annotations

from datetime import timedelta

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.jobs import services
from apps.jobs.models import JobStatus
from tests.factories.jobs_factories import (
    JobCategoryFactory,
    JobLocationFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.api]


def test_committee_only_job_creation(user, committee_user):
    category = JobCategoryFactory()
    location = JobLocationFactory()

    with pytest.raises(PermissionDenied):
        services.create_job_post(
            actor=user,
            title="Blocked Job",
            organization_name="Org",
            description="Description",
            category=category,
            location=location,
        )

    job = services.create_job_post(
        actor=committee_user,
        title="Allowed Job",
        organization_name="Org",
        description="Description",
        category=category,
        location=location,
    )

    assert job.status == JobStatus.DRAFT


def test_published_jobs_are_public_and_clicks_are_tracked(
    api_client, committee_user
):
    job = services.create_job_post(
        actor=committee_user,
        title="Public Job",
        organization_name="Org",
        description="Description",
    )
    services.publish_job_post(job=job, actor=committee_user)

    list_response = api_client.get(
        reverse("job-list", kwargs={"version": "v1"})
    )
    click_response = api_client.post(
        reverse("job-track-click", kwargs={"version": "v1", "pk": job.id}),
        {},
        format="json",
    )
    job.refresh_from_db()

    assert list_response.status_code == 200
    assert list_response.json()["count"] == 1
    assert click_response.status_code == 201
    assert job.total_clicks == 1


def test_expired_jobs_auto_close(committee_user):
    job = services.create_job_post(
        actor=committee_user,
        title="Expired Job",
        organization_name="Org",
        description="Description",
        deadline=timezone.now() + timedelta(days=1),
    )
    services.publish_job_post(job=job, actor=committee_user)
    job.deadline = timezone.now() - timedelta(minutes=1)
    job.save(update_fields=["deadline", "updated_at"])

    closed = services.close_expired_jobs()
    job.refresh_from_db()

    assert closed == 1
    assert job.status == JobStatus.CLOSED


def test_archived_job_cannot_be_republished(committee_user):
    job = services.create_job_post(
        actor=committee_user,
        title="Archived Job",
        organization_name="Org",
        description="Description",
    )
    services.archive_job_post(job=job, actor=committee_user)

    with pytest.raises(ValidationError):
        services.publish_job_post(job=job, actor=committee_user)
