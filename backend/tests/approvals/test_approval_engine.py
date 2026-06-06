from __future__ import annotations

import pytest
from django.core.exceptions import PermissionDenied, ValidationError

from apps.approvals.models import ApprovalOutcome, ApprovalRule, ApprovalVote
from apps.approvals.services import vote_submission_service
from apps.core.choices import ApprovalStatus
from tests.factories.approvals_factories import (
    ApprovalRequestFactory,
    ApprovalRuleFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.governance]


def test_majority_vote_resolves_after_three_approvals(
    committee_users,
    regular_member,
):
    rule = ApprovalRuleFactory(
        action_type=ApprovalRule.ActionType.MEMBERSHIP_APPLICATION,
        rule_type=ApprovalRule.RuleType.MAJORITY,
        required_approvals=3,
        required_positions=[],
    )
    request = ApprovalRequestFactory(
        rule=rule,
        content_object=regular_member,
    )

    for voter in committee_users[:3]:
        vote_submission_service(
            approval_request=request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )
    request.refresh_from_db()

    assert request.status == ApprovalStatus.APPROVED
    assert ApprovalOutcome.objects.filter(approval_request=request).exists()


def test_finance_position_based_rule_requires_configured_positions(
    unanimous_finance_rule,
    president_user,
    finance_user,
    accountant_user,
    secretary_user,
    regular_member,
):
    request = ApprovalRequestFactory(
        rule=unanimous_finance_rule,
        content_object=regular_member,
    )

    with pytest.raises(PermissionDenied):
        vote_submission_service(
            approval_request=request,
            voter=secretary_user,
            decision=ApprovalVote.Decision.APPROVE,
        )

    for voter in (president_user, finance_user, accountant_user):
        vote_submission_service(
            approval_request=request,
            voter=voter,
            decision=ApprovalVote.Decision.APPROVE,
        )
    request.refresh_from_db()

    assert request.status == ApprovalStatus.APPROVED


def test_duplicate_votes_and_vote_mutation_are_blocked(
    approval_request,
    president_user,
):
    vote = vote_submission_service(
        approval_request=approval_request,
        voter=president_user,
        decision=ApprovalVote.Decision.APPROVE,
    )

    with pytest.raises(ValidationError):
        vote_submission_service(
            approval_request=approval_request,
            voter=president_user,
            decision=ApprovalVote.Decision.REJECT,
        )

    vote.decision = ApprovalVote.Decision.REJECT
    with pytest.raises(ValidationError):
        vote.save()


def test_generic_foreign_key_target_resolution(approval_request):
    assert approval_request.content_object is not None
    assert str(approval_request.content_object.id) == str(
        approval_request.object_id
    )
