from __future__ import annotations

import pytest

from apps.approvals.models import ApprovalRule
from tests.factories.approvals_factories import (
    ApprovalRequestFactory,
    ApprovalRuleFactory,
)
from tests.factories.members_factories import MembershipApplicationFactory


@pytest.fixture()
def majority_rule():
    """Three-of-five majority approval rule."""
    return ApprovalRuleFactory(
        action_type=ApprovalRule.ActionType.MEMBERSHIP_APPLICATION,
        rule_type=ApprovalRule.RuleType.MAJORITY,
        required_approvals=3,
    )


@pytest.fixture()
def unanimous_finance_rule():
    """Finance approval rule requiring the three finance positions."""
    return ApprovalRuleFactory(
        action_type=ApprovalRule.ActionType.FINANCE_TRANSACTION,
        rule_type=ApprovalRule.RuleType.POSITION_BASED,
        required_approvals=3,
        required_positions=["president", "finance", "accountant"],
    )


@pytest.fixture()
def approval_ready_application():
    """Membership application ready to attach to approval workflows."""
    return MembershipApplicationFactory()


@pytest.fixture()
def approval_request(majority_rule, approval_ready_application, user):
    """Pending approval request against a real application target."""
    return ApprovalRequestFactory(
        rule=majority_rule,
        content_object=approval_ready_application,
        requested_by=user,
    )
