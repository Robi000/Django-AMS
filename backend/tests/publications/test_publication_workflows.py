from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError

from apps.approvals.models import ApprovalVote
from apps.approvals.services import vote_submission_service
from apps.publications import services
from apps.publications.models import PublicationReaction, PublicationStatus
from tests.factories.publications_factories import PublicationCategoryFactory

pytestmark = [pytest.mark.django_db, pytest.mark.governance]


def test_publication_publishes_after_three_committee_approvals(
    regular_member,
    committee_users,
):
    publication = services.create_publication(
        author_user=regular_member.user,
        title="Governed Wetland Report",
        abstract="Wetland restoration summary.",
        content="Full governed publication body.",
        category=PublicationCategoryFactory(),
    )
    services.submit_publication(
        publication=publication,
        submitted_by=regular_member.user,
    )

    for voter in committee_users[:3]:
        vote_submission_service(
            approval_request=publication.approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )
    publication.refresh_from_db()

    assert publication.status == PublicationStatus.PUBLISHED
    assert publication.published_at is not None
    assert publication.committee_vote_count == 3


def test_publication_rejection_preserves_governance_history(
    regular_member,
    committee_users,
):
    publication = services.create_publication(
        author_user=regular_member.user,
        title="Rejected Publication",
        abstract="Abstract.",
        content="Content.",
    )
    services.submit_publication(
        publication=publication,
        submitted_by=regular_member.user,
    )

    for voter in committee_users[:3]:
        vote_submission_service(
            approval_request=publication.approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.REJECT,
        )
    publication.refresh_from_db()

    assert publication.status == PublicationStatus.REJECTED
    assert publication.reviews.exists()
    assert publication.approval_request.outcome is not None


def test_member_reaction_is_unique_per_publication(
    regular_member,
    committee_users,
):
    publication = services.create_publication(
        author_user=regular_member.user,
        title="Reaction Publication",
        abstract="Abstract.",
        content="Content.",
    )
    publication.status = PublicationStatus.PUBLISHED
    publication.save(update_fields=["status", "updated_at"])

    services.react_to_publication(
        publication=publication,
        member=regular_member,
        reaction_type="useful",
    )
    services.react_to_publication(
        publication=publication,
        member=regular_member,
        reaction_type="insightful",
    )

    assert (
        PublicationReaction.objects.filter(publication=publication).count()
        == 1
    )
    assert publication.reactions.get().reaction_type == "insightful"


def test_unpublished_publication_cannot_receive_reactions(regular_member):
    publication = services.create_publication(
        author_user=regular_member.user,
        title="Draft Reaction Blocked",
        abstract="Abstract.",
        content="Content.",
    )

    with pytest.raises(ValidationError):
        services.react_to_publication(
            publication=publication,
            member=regular_member,
        )
