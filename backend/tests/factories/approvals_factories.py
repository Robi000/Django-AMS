from __future__ import annotations

import factory
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from apps.approvals.models import ApprovalRequest, ApprovalRule, ApprovalVote
from apps.core.choices import ApprovalStatus

from .accounts_factories import CommitteeUserFactory, UserFactory
from .members_factories import MemberFactory


class ApprovalRuleFactory(factory.django.DjangoModelFactory):
    """Reusable active approval rule."""

    class Meta:
        model = ApprovalRule

    name = factory.Sequence(lambda n: f"Approval Rule {n}")
    action_type = ApprovalRule.ActionType.GENERIC
    rule_type = ApprovalRule.RuleType.MAJORITY
    required_approvals = 3
    required_positions = [
        "president",
        "deputy_president",
        "secretary",
        "finance",
        "accountant",
    ]
    is_active = True


class ApprovalRequestFactory(factory.django.DjangoModelFactory):
    """Generic approval request targeting a real model instance."""

    class Meta:
        model = ApprovalRequest

    rule = factory.SubFactory(ApprovalRuleFactory)
    requested_by = factory.SubFactory(UserFactory)
    status = ApprovalStatus.PENDING
    action_type = factory.SelfAttribute("rule.action_type")

    @factory.lazy_attribute
    def content_object(self):
        return MemberFactory()

    @factory.lazy_attribute
    def content_type(self):
        return ContentType.objects.get_for_model(self.content_object)

    @factory.lazy_attribute
    def object_id(self):
        return str(self.content_object.id)


class ApprovalVoteFactory(factory.django.DjangoModelFactory):
    """Immutable committee vote."""

    class Meta:
        model = ApprovalVote

    approval_request = factory.SubFactory(ApprovalRequestFactory)
    voter = factory.SubFactory(CommitteeUserFactory)
    decision = ApprovalVote.Decision.APPROVE
    committee_position = "secretary"
    comments = "Approved."
    timestamp = factory.LazyFunction(timezone.now)
