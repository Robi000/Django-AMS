from __future__ import annotations

from datetime import timedelta

import factory
from django.utils import timezone

from apps.jobs.models import (
    EmploymentType,
    ExperienceLevel,
    JobCategory,
    JobLocation,
    JobPost,
    JobStatus,
    JobVisibility,
)

from .accounts_factories import CommitteeUserFactory


class JobCategoryFactory(factory.django.DjangoModelFactory):
    """Job category factory."""

    class Meta:
        model = JobCategory
        django_get_or_create = ("slug",)

    name = factory.Sequence(lambda n: f"Research Jobs {n}")
    slug = factory.Sequence(lambda n: f"research-jobs-{n}")
    is_active = True


class JobLocationFactory(factory.django.DjangoModelFactory):
    """Job location factory."""

    class Meta:
        model = JobLocation

    country = "Ethiopia"
    region = "Addis Ababa"
    city = "Addis Ababa"
    remote_allowed = False


class JobPostFactory(factory.django.DjangoModelFactory):
    """Committee-governed job post factory."""

    class Meta:
        model = JobPost

    title = factory.Sequence(lambda n: f"Environmental Specialist {n}")
    slug = factory.Sequence(lambda n: f"environmental-specialist-{n}")
    organization_name = "Environmental Association"
    description = "Professional environmental opportunity."
    requirements = "Experience in environmental programs."
    responsibilities = "Coordinate field activities."
    employment_type = EmploymentType.FULL_TIME
    experience_level = ExperienceLevel.ANY
    category = factory.SubFactory(JobCategoryFactory)
    location = factory.SubFactory(JobLocationFactory)
    status = JobStatus.DRAFT
    visibility = JobVisibility.PUBLIC
    deadline = factory.LazyFunction(
        lambda: timezone.now() + timedelta(days=30)
    )
    created_by = factory.SubFactory(CommitteeUserFactory)
    updated_by = factory.SelfAttribute("created_by")


class PublishedJobPostFactory(JobPostFactory):
    """Published public job post factory."""

    status = JobStatus.PUBLISHED
    published_at = factory.LazyFunction(timezone.now)
    published_by = factory.SelfAttribute("created_by")
