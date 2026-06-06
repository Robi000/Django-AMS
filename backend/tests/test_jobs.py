from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CommitteeProfile, User
from apps.jobs import services
from apps.jobs.models import (
    JobApplicationClick,
    JobCategory,
    JobLocation,
    JobPost,
    JobStatus,
    JobVisibility,
)
from apps.jobs.tasks import close_expired_jobs as close_expired_jobs_task
from apps.members.models import Member, MembershipType


@pytest.fixture()
def membership_type():
    return MembershipType.objects.create(
        name=MembershipType.Type.REGULAR,
        fee_amount=Decimal("100.00"),
        validity_period_months=12,
    )


@pytest.fixture()
def category():
    return JobCategory.objects.create(
        name="Research",
        slug="research",
        description="Research opportunities",
    )


@pytest.fixture()
def location():
    return JobLocation.objects.create(
        country="Ethiopia",
        region="Addis Ababa",
        city="Addis Ababa",
        remote_allowed=True,
    )


def make_user(email: str) -> User:
    return User.objects.create_user(email=email, password="StrongerPass123!")


def make_member(
    email: str, membership_type: MembershipType
) -> tuple[User, Member]:
    user = make_user(email)
    member = Member.objects.create(
        user=user,
        membership_type=membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )
    return user, member


def make_committee_user(email: str, position: str = "secretary") -> User:
    user = make_user(email)
    CommitteeProfile.objects.create(user=user, position=position)
    user.refresh_from_db()
    return user


def make_job(
    actor: User,
    category: JobCategory,
    location: JobLocation,
    *,
    title: str = "Environmental Research Officer",
    deadline=None,
    visibility: str = JobVisibility.PUBLIC,
) -> JobPost:
    return services.create_job_post(
        actor=actor,
        title=title,
        organization_name="Green Association",
        description="Coordinate applied environmental research.",
        requirements="Experience in field research.",
        responsibilities="Lead field assessments.",
        category=category,
        location=location,
        external_application_url="https://example.com/apply",
        application_email="jobs@example.com",
        visibility=visibility,
        deadline=deadline,
    )


@pytest.mark.django_db
def test_job_slug_uniqueness(category, location):
    committee = make_committee_user("job-slug-committee@example.com")

    first = make_job(committee, category, location, title="Field Researcher")
    second = make_job(committee, category, location, title="Field Researcher")

    assert first.slug == "field-researcher"
    assert second.slug == "field-researcher-2"


@pytest.mark.django_db
def test_member_cannot_create_job(category, location, membership_type):
    member_user, _member = make_member(
        "member-job-create@example.com", membership_type
    )

    with pytest.raises(PermissionDenied):
        make_job(member_user, category, location)


@pytest.mark.django_db
def test_committee_can_create_publish_close_and_archive_job(
    category, location
):
    committee = make_committee_user("job-governance@example.com")
    job = make_job(committee, category, location)

    services.publish_job_post(job=job, actor=committee)
    job.refresh_from_db()
    assert job.status == JobStatus.PUBLISHED
    assert job.published_by == committee

    services.close_job_post(job=job, actor=committee, reason="Filled")
    job.refresh_from_db()
    assert job.status == JobStatus.CLOSED
    assert job.closed_at is not None

    services.archive_job_post(job=job, actor=committee, reason="Old listing")
    job.refresh_from_db()
    assert job.status == JobStatus.ARCHIVED
    assert job.archived_at is not None


@pytest.mark.django_db
def test_expired_jobs_auto_close(category, location):
    committee = make_committee_user("job-expiry@example.com")
    expired = make_job(
        committee,
        category,
        location,
        title="Expired role",
        deadline=timezone.now() - timedelta(hours=1),
    )
    active = make_job(
        committee,
        category,
        location,
        title="Active role",
        deadline=timezone.now() + timedelta(days=7),
    )
    expired.status = JobStatus.PUBLISHED
    active.status = JobStatus.PUBLISHED
    expired.save(update_fields=["status", "updated_at"])
    active.save(update_fields=["status", "updated_at"])

    processed = services.close_expired_jobs()

    expired.refresh_from_db()
    active.refresh_from_db()
    assert processed == 1
    assert expired.status == JobStatus.CLOSED
    assert active.status == JobStatus.PUBLISHED


@pytest.mark.django_db
def test_celery_task_wrapper_closes_expired_jobs(category, location):
    committee = make_committee_user("job-task@example.com")
    job = make_job(
        committee,
        category,
        location,
        deadline=timezone.now() - timedelta(days=1),
    )
    job.status = JobStatus.PUBLISHED
    job.save(update_fields=["status", "updated_at"])

    processed = close_expired_jobs_task()

    job.refresh_from_db()
    assert processed == 1
    assert job.status == JobStatus.CLOSED


@pytest.mark.django_db
def test_click_tracking_increments_and_records_member(
    category,
    location,
    membership_type,
):
    committee = make_committee_user("job-click-committee@example.com")
    member_user, member = make_member(
        "job-click-member@example.com", membership_type
    )
    job = services.publish_job_post(
        job=make_job(committee, category, location),
        actor=committee,
    )
    request = type(
        "Request",
        (),
        {
            "META": {
                "REMOTE_ADDR": "127.0.0.1",
                "HTTP_USER_AGENT": "pytest-agent",
            }
        },
    )()

    click = services.record_job_click(job=job, request=request, member=member)

    job.refresh_from_db()
    assert click.member == member
    assert click.ip_address == "127.0.0.1"
    assert job.total_clicks == 1
    assert member_user.member.job_application_clicks.count() == 1


@pytest.mark.django_db
def test_click_tracking_rejects_draft_jobs(category, location):
    committee = make_committee_user("job-click-draft@example.com")
    job = make_job(committee, category, location)

    with pytest.raises(ValidationError):
        services.record_job_click(job=job)


@pytest.mark.django_db
def test_public_api_only_lists_published_public_jobs(category, location):
    committee = make_committee_user("job-api-public@example.com")
    published = services.publish_job_post(
        job=make_job(committee, category, location, title="Published job"),
        actor=committee,
    )
    make_job(committee, category, location, title="Draft job")
    members_only = services.publish_job_post(
        job=make_job(
            committee,
            category,
            location,
            title="Member-only job",
            visibility=JobVisibility.MEMBERS,
        ),
        actor=committee,
    )
    client = APIClient()

    response = client.get(reverse("job-list", kwargs={"version": "v1"}))

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["results"][0]["id"] == str(published.id)
    assert members_only.id != published.id


@pytest.mark.django_db
def test_committee_api_create_publish_filter_and_order(category, location):
    committee = make_committee_user("job-api-committee@example.com")
    client = APIClient()
    client.force_authenticate(committee)

    create_response = client.post(
        reverse("job-list", kwargs={"version": "v1"}),
        {
            "title": "API Job",
            "organization_name": "Green Association",
            "description": "API-created opportunity",
            "category": str(category.id),
            "location": str(location.id),
            "deadline": (timezone.now() + timedelta(days=10)).isoformat(),
        },
        format="json",
    )
    job_id = create_response.json()["id"]
    publish_response = client.post(
        reverse("job-publish", kwargs={"version": "v1", "pk": job_id}),
        {},
        format="json",
    )
    list_response = client.get(
        reverse("job-list", kwargs={"version": "v1"}),
        {
            "category": str(category.id),
            "country": "Ethiopia",
            "remote_allowed": "true",
            "published_only": "true",
            "ordering": "-deadline",
        },
    )

    assert create_response.status_code == 201
    assert publish_response.status_code == 200
    assert list_response.status_code == 200
    assert list_response.json()["count"] == 1
    assert list_response.json()["results"][0]["id"] == job_id


@pytest.mark.django_db
def test_member_api_cannot_create_job(category, location, membership_type):
    member_user, _member = make_member(
        "job-member-api@example.com", membership_type
    )
    client = APIClient()
    client.force_authenticate(member_user)

    response = client.post(
        reverse("job-list", kwargs={"version": "v1"}),
        {
            "title": "Forbidden Job",
            "organization_name": "Green Association",
            "description": "Should not be allowed",
            "category": str(category.id),
            "location": str(location.id),
        },
        format="json",
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_public_track_click_endpoint(category, location):
    committee = make_committee_user("job-track-api@example.com")
    job = services.publish_job_post(
        job=make_job(committee, category, location),
        actor=committee,
    )
    client = APIClient()

    response = client.post(
        reverse(
            "job-track-click", kwargs={"version": "v1", "pk": str(job.id)}
        ),
        HTTP_USER_AGENT="public-test-agent",
        REMOTE_ADDR="127.0.0.2",
    )

    job.refresh_from_db()
    assert response.status_code == 201
    assert job.total_clicks == 1
    assert JobApplicationClick.objects.filter(
        job_post=job, member__isnull=True
    ).exists()
