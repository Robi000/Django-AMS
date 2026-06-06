from __future__ import annotations

import factory
from django.utils import timezone

from apps.core.choices import ApprovalStatus
from apps.publications.models import (
    Publication,
    PublicationCategory,
    PublicationReview,
    PublicationStatus,
    PublicationVisibility,
    ReviewDecision,
)

from .accounts_factories import CommitteeUserFactory
from .members_factories import MemberFactory


class PublicationCategoryFactory(factory.django.DjangoModelFactory):
    """Publication category taxonomy factory."""

    class Meta:
        model = PublicationCategory
        django_get_or_create = ("slug",)

    name = factory.Sequence(lambda n: f"Research {n}")
    slug = factory.Sequence(lambda n: f"research-{n}")
    is_active = True


class PublicationFactory(factory.django.DjangoModelFactory):
    """Governance-controlled publication draft by default."""

    class Meta:
        model = Publication

    title = factory.Sequence(lambda n: f"Publication {n}")
    slug = factory.Sequence(lambda n: f"publication-{n}")
    abstract = "Short environmental research abstract."
    content = "Full environmental research content."
    category = factory.SubFactory(PublicationCategoryFactory)
    author_member = factory.SubFactory(MemberFactory)
    author_user = factory.SelfAttribute("author_member.user")
    author_name_snapshot = factory.LazyAttribute(
        lambda obj: obj.author_user.get_full_name()
    )
    author_email_snapshot = factory.SelfAttribute("author_user.email")
    status = PublicationStatus.DRAFT
    approval_status = ApprovalStatus.PENDING
    visibility = PublicationVisibility.MEMBERS
    allow_public_access = False


class PublishedPublicationFactory(PublicationFactory):
    """Published publication visible to members."""

    status = PublicationStatus.PUBLISHED
    approval_status = ApprovalStatus.APPROVED
    published_at = factory.LazyFunction(timezone.now)


class PublicationReviewFactory(factory.django.DjangoModelFactory):
    """Committee moderation note factory."""

    class Meta:
        model = PublicationReview

    publication = factory.SubFactory(PublicationFactory)
    reviewer = factory.SubFactory(CommitteeUserFactory)
    decision = ReviewDecision.COMMENT
    comments = "Review note."
    reviewed_at = factory.LazyFunction(timezone.now)
