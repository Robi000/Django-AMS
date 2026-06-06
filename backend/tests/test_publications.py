from __future__ import annotations

import re
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CommitteeProfile, User
from apps.approvals.models import ApprovalRule, ApprovalVote
from apps.approvals.services import vote_submission_service
from apps.core.choices import ApprovalStatus
from apps.core.utils.files import (
    generate_uuid_filename,
    publication_attachment_upload_path,
)
from apps.members.models import Member, MembershipType
from apps.publications import services
from apps.publications.models import (
    Publication,
    PublicationCategory,
    PublicationReaction,
    PublicationReview,
    PublicationStatus,
    PublicationTag,
    PublicationVisibility,
    ReactionType,
)


@pytest.fixture()
def membership_type():
    return MembershipType.objects.create(
        name=MembershipType.Type.REGULAR,
        fee_amount=Decimal("100.00"),
        validity_period_months=12,
    )


def make_member(
    email: str, membership_type: MembershipType
) -> tuple[User, Member]:
    user = User.objects.create_user(email=email, password="StrongerPass123!")
    user.profile.first_name = email.split("@")[0]
    user.profile.last_name = "Author"
    user.profile.save(update_fields=["first_name", "last_name", "updated_at"])
    member = Member.objects.create(
        user=user,
        membership_type=membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )
    return user, member


def make_committee_user(email: str, position: str) -> User:
    user = User.objects.create_user(email=email, password="StrongerPass123!")
    CommitteeProfile.objects.create(user=user, position=position)
    user.refresh_from_db()
    return user


def make_publication(
    user: User,
    *,
    title: str = "Wetland Restoration",
    allow_public_access: bool = False,
) -> Publication:
    return services.create_publication(
        author_user=user,
        title=title,
        abstract="Professional abstract",
        content="Long-form publication content",
        allow_public_access=allow_public_access,
    )


@pytest.mark.django_db
def test_publication_survives_author_user_and_member_deletion(membership_type):
    user, member = make_member("retention-author@example.com", membership_type)
    publication = make_publication(user)
    snapshot_name = publication.author_name_snapshot
    snapshot_email = publication.author_email_snapshot

    user.delete()

    publication.refresh_from_db()
    assert Publication.objects.filter(pk=publication.pk).exists()
    assert publication.author_user is None
    assert publication.author_member is None
    assert not Member.objects.filter(pk=member.pk).exists()
    assert publication.author_name_snapshot == snapshot_name
    assert publication.author_email_snapshot == snapshot_email


@pytest.mark.django_db
def test_publication_reaction_unique_per_member(membership_type):
    user, member = make_member("reactor@example.com", membership_type)
    publication = make_publication(user)
    services.publish_publication(publication=publication, reason="seed")
    PublicationReaction.objects.create(
        publication=publication,
        member=member,
        reaction_type=ReactionType.USEFUL,
    )

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            PublicationReaction.objects.create(
                publication=publication,
                member=member,
                reaction_type=ReactionType.INSIGHTFUL,
            )


@pytest.mark.django_db
def test_slug_uniqueness_and_author_snapshots(membership_type):
    user, _member = make_member("snapshot@example.com", membership_type)

    first = make_publication(user, title="Climate Policy")
    second = make_publication(user, title="Climate Policy")

    assert first.slug == "climate-policy"
    assert second.slug == "climate-policy-2"
    assert first.author_name_snapshot == "snapshot Author"
    assert first.author_email_snapshot == "snapshot@example.com"


@pytest.mark.django_db
def test_publication_submission_creates_approval_request(membership_type):
    user, _member = make_member(
        "submit-publication@example.com", membership_type
    )
    publication = make_publication(user)

    submitted = services.submit_publication(
        publication=publication,
        submitted_by=user,
    )

    assert submitted.status == PublicationStatus.SUBMITTED
    assert submitted.approval_request is not None
    assert (
        submitted.approval_request.action_type
        == ApprovalRule.ActionType.PUBLICATION_REVIEW
    )
    assert submitted.approval_request.rule.required_approvals == 3


@pytest.mark.django_db
def test_publication_publishes_after_three_committee_approvals(
    membership_type,
):
    user, _member = make_member(
        "approved-publication@example.com", membership_type
    )
    publication = services.submit_publication(
        publication=make_publication(user),
        submitted_by=user,
    )
    voters = [
        make_committee_user("pub-president@example.com", "president"),
        make_committee_user("pub-secretary@example.com", "secretary"),
        make_committee_user("pub-finance@example.com", "finance"),
    ]

    for voter in voters:
        vote_submission_service(
            approval_request=publication.approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )

    publication.refresh_from_db()
    assert publication.status == PublicationStatus.PUBLISHED
    assert publication.approval_status == ApprovalStatus.APPROVED
    assert publication.committee_vote_count == 3
    assert publication.published_at is not None
    assert PublicationReview.objects.filter(
        publication=publication,
        decision="approved_note",
    ).exists()


@pytest.mark.django_db
def test_publication_rejection_workflow(membership_type):
    user, _member = make_member(
        "rejected-publication@example.com", membership_type
    )
    publication = services.submit_publication(
        publication=make_publication(user),
        submitted_by=user,
    )
    voters = [
        make_committee_user("reject-president@example.com", "president"),
        make_committee_user("reject-secretary@example.com", "secretary"),
        make_committee_user("reject-finance@example.com", "finance"),
    ]

    for voter in voters:
        vote_submission_service(
            approval_request=publication.approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.REJECT,
        )

    publication.refresh_from_db()
    assert publication.status == PublicationStatus.REJECTED
    assert publication.approval_status == ApprovalStatus.REJECTED
    assert PublicationReview.objects.filter(
        publication=publication,
        decision="rejected_note",
    ).exists()


@pytest.mark.django_db
def test_publication_revision_workflow(membership_type):
    user, _member = make_member(
        "revision-publication@example.com", membership_type
    )
    reviewer = make_committee_user(
        "revision-secretary@example.com", "secretary"
    )
    publication = services.submit_publication(
        publication=make_publication(user),
        submitted_by=user,
    )

    review = services.request_revision(
        publication=publication,
        reviewer=reviewer,
        notes="Clarify methodology.",
    )

    publication.refresh_from_db()
    assert publication.status == PublicationStatus.REVISION_REQUESTED
    assert publication.revision_requested is True
    assert review.revision_required is True


@pytest.mark.django_db
def test_publication_api_public_visibility_and_filtering(membership_type):
    client = APIClient()
    user, _member = make_member("api-publication@example.com", membership_type)
    category = PublicationCategory.objects.create(
        name="Research",
        slug="research",
    )
    tag = PublicationTag.objects.create(name="Water", slug="water")
    public_publication = services.create_publication(
        author_user=user,
        title="Public Water Report",
        abstract="Public abstract",
        content="Public content",
        category=category,
        tags=[tag],
        allow_public_access=True,
    )
    services.publish_publication(publication=public_publication)
    private_publication = make_publication(user, title="Member Only Report")
    services.publish_publication(publication=private_publication)

    response = client.get(
        reverse("publication-list", kwargs={"version": "v1"}),
        {"category": str(category.id), "published_only": "true"},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 1
    result = response.json()["results"][0]
    assert result["title"] == "Public Water Report"
    assert result["approval_progress"]["required"] == 3


@pytest.mark.django_db
def test_publication_api_create_submit_and_no_publish_endpoint(
    membership_type,
):
    client = APIClient()
    user, _member = make_member(
        "api-create-publication@example.com", membership_type
    )
    client.force_authenticate(user)

    create_response = client.post(
        reverse("publication-list", kwargs={"version": "v1"}),
        {
            "title": "Submitted by API",
            "abstract": "API abstract",
            "content": "API content",
            "visibility": PublicationVisibility.MEMBERS,
        },
        format="json",
    )
    publication_id = create_response.json()["id"]
    submit_response = client.post(
        reverse(
            "publication-submit",
            kwargs={"version": "v1", "pk": publication_id},
        )
    )
    publish_response = client.post(
        f"/api/v1/publications/{publication_id}/publish/"
    )

    assert create_response.status_code == 201
    assert submit_response.status_code == 200
    assert publish_response.status_code == 404
    assert (
        Publication.objects.get(pk=publication_id).approval_request is not None
    )


def test_publication_upload_path_uses_uuid_and_date_structure():
    filename = generate_uuid_filename("report.PDF")
    path = publication_attachment_upload_path(None, "report.PDF")

    assert filename.endswith(".pdf")
    assert re.match(
        r"^publications/\d{4}/\d{2}/\d{2}/" r"[0-9a-f-]{36}\.pdf$",
        path,
    )
