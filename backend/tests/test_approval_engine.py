from __future__ import annotations

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient

from apps.accounts.models import CommitteeProfile, User
from apps.approvals.models import (
    ApprovalAuditTrail,
    ApprovalOutcome,
    ApprovalRule,
    ApprovalVote,
)
from apps.approvals.services import (
    create_approval_request,
    vote_submission_service,
)
from apps.core.choices import ApprovalStatus, MembershipStatus
from apps.members.models import Member, MembershipApplication, MembershipType


@pytest.fixture()
def membership_type():
    return MembershipType.objects.create(
        name="Regular",
        fee_amount=Decimal("100.00"),
        validity_period_months=12,
    )


@pytest.fixture()
def applicant():
    return User.objects.create_user(
        email="approval-applicant@example.com",
        password="StrongerPass123!",
    )


@pytest.fixture()
def application(applicant, membership_type):
    return MembershipApplication.objects.create(
        applicant=applicant,
        membership_type=membership_type,
        professional_background="Watershed restoration",
    )


def committee_user(email: str, position: str) -> User:
    user = User.objects.create_user(email=email, password="StrongerPass123!")
    CommitteeProfile.objects.create(user=user, position=position)
    user.refresh_from_db()
    return user


@pytest.mark.django_db
def test_majority_approval_generates_outcome_and_updates_target(application):
    approval_request = create_approval_request(
        target=application,
        requested_by=application.applicant,
        action_type=ApprovalRule.ActionType.MEMBERSHIP_APPLICATION,
    )
    voters = [
        committee_user("president-vote@example.com", "president"),
        committee_user("secretary-vote@example.com", "secretary"),
        committee_user("finance-vote@example.com", "finance"),
    ]

    for voter in voters:
        vote_submission_service(
            approval_request=approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )

    approval_request.refresh_from_db()
    application.refresh_from_db()

    assert approval_request.status == ApprovalStatus.APPROVED
    assert application.status == MembershipStatus.ACTIVE
    assert Member.objects.filter(
        user=application.applicant,
        membership_type=application.membership_type,
        status=MembershipStatus.ACTIVE,
    ).exists()
    assert ApprovalOutcome.objects.filter(
        approval_request=approval_request,
        final_status=ApprovalStatus.APPROVED,
    ).exists()


@pytest.mark.django_db
def test_duplicate_vote_is_rejected(application):
    approval_request = create_approval_request(
        target=application,
        requested_by=application.applicant,
        action_type=ApprovalRule.ActionType.MEMBERSHIP_APPLICATION,
    )
    voter = committee_user("duplicate-voter@example.com", "secretary")

    vote_submission_service(
        approval_request=approval_request,
        voter=voter,
        decision=ApprovalVote.Decision.APPROVE,
    )

    with pytest.raises(ValidationError):
        vote_submission_service(
            approval_request=approval_request,
            voter=voter,
            decision=ApprovalVote.Decision.REJECT,
        )


@pytest.mark.django_db
def test_approval_vote_is_immutable(application):
    approval_request = create_approval_request(
        target=application,
        requested_by=application.applicant,
        action_type=ApprovalRule.ActionType.MEMBERSHIP_APPLICATION,
    )
    voter = committee_user("immutable-voter@example.com", "secretary")
    vote = vote_submission_service(
        approval_request=approval_request,
        voter=voter,
        decision=ApprovalVote.Decision.APPROVE,
    )

    vote.comments = "changed"

    with pytest.raises(ValidationError):
        vote.save()


@pytest.mark.django_db
def test_audit_trail_records_creation_and_vote(application):
    approval_request = create_approval_request(
        target=application,
        requested_by=application.applicant,
        action_type=ApprovalRule.ActionType.MEMBERSHIP_APPLICATION,
    )
    voter = committee_user("audit-voter@example.com", "secretary")

    vote_submission_service(
        approval_request=approval_request,
        voter=voter,
        decision=ApprovalVote.Decision.APPROVE,
    )

    assert ApprovalAuditTrail.objects.filter(
        approval_request=approval_request,
        action=ApprovalAuditTrail.Action.CREATED,
    ).exists()
    assert ApprovalAuditTrail.objects.filter(
        approval_request=approval_request,
        action=ApprovalAuditTrail.Action.VOTED,
    ).exists()


@pytest.mark.django_db
def test_approval_api_pending_and_vote(application):
    approval_request = create_approval_request(
        target=application,
        requested_by=application.applicant,
        action_type=ApprovalRule.ActionType.MEMBERSHIP_APPLICATION,
    )
    voter = committee_user("api-voter@example.com", "secretary")
    client = APIClient()
    client.force_authenticate(voter)

    pending_response = client.get("/api/v1/approvals/pending/")
    vote_response = client.post(
        "/api/v1/approvals/vote/",
        {
            "approval_request": str(approval_request.id),
            "decision": ApprovalVote.Decision.APPROVE,
            "comments": "Eligible application",
        },
        format="json",
    )

    assert pending_response.status_code == 200
    assert pending_response.json()["count"] == 1
    assert vote_response.status_code == 201
    assert ApprovalVote.objects.filter(
        approval_request=approval_request,
        voter=voter,
    ).exists()


@pytest.mark.django_db
def test_super_admin_can_vote(application):
    approval_request = create_approval_request(
        target=application,
        requested_by=application.applicant,
        action_type=ApprovalRule.ActionType.MEMBERSHIP_APPLICATION,
    )
    super_admin = User.objects.create_superuser(
        email="approval-super-admin@example.com",
        password="StrongerPass123!",
    )
    client = APIClient()
    client.force_authenticate(super_admin)

    response = client.post(
        "/api/v1/approvals/vote/",
        {
            "approval_request": str(approval_request.id),
            "decision": ApprovalVote.Decision.APPROVE,
            "comments": "Super admin governance approval.",
        },
        format="json",
    )

    assert response.status_code == 201
    assert ApprovalVote.objects.filter(
        approval_request=approval_request,
        voter=super_admin,
        committee_position="super_admin",
    ).exists()


@pytest.mark.django_db
def test_non_committee_user_cannot_vote(application):
    approval_request = create_approval_request(
        target=application,
        requested_by=application.applicant,
        action_type=ApprovalRule.ActionType.MEMBERSHIP_APPLICATION,
    )
    client = APIClient()
    client.force_authenticate(application.applicant)

    response = client.post(
        "/api/v1/approvals/vote/",
        {
            "approval_request": str(approval_request.id),
            "decision": ApprovalVote.Decision.APPROVE,
        },
        format="json",
    )

    assert response.status_code == 403
