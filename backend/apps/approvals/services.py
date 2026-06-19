from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import CommitteeProfile
from apps.core.choices import ApprovalStatus, MembershipStatus
from apps.core.utils.permissions import is_committee_member, is_super_admin

from .models import (
    ApprovalAuditTrail,
    ApprovalOutcome,
    ApprovalRequest,
    ApprovalRule,
    ApprovalVote,
)


@dataclass(frozen=True)
class EvaluationResult:
    """Current approval evaluation state."""

    final_status: str | None
    reason: str
    approve_count: int
    reject_count: int
    abstain_count: int
    required_approvals: int


def default_rule_definition(action_type: str) -> dict[str, Any]:
    """Return default governance settings for known action types."""
    if action_type == ApprovalRule.ActionType.FINANCE_TRANSACTION:
        return {
            "name": "Finance executive approval",
            "rule_type": ApprovalRule.RuleType.POSITION_BASED,
            "required_approvals": 3,
            "required_positions": [
                CommitteeProfile.Position.PRESIDENT,
                CommitteeProfile.Position.FINANCE,
                CommitteeProfile.Position.ACCOUNTANT,
            ],
        }
    if action_type == ApprovalRule.ActionType.DOCUMENT_REVIEW:
        return {
            "name": "Document review approval",
            "rule_type": ApprovalRule.RuleType.POSITION_BASED,
            "required_approvals": 1,
            "required_positions": [
                CommitteeProfile.Position.SECRETARY,
            ],
        }
    if action_type == ApprovalRule.ActionType.DOCUMENT_APPROVAL:
        return {
            "name": "Document approval workflow",
            "rule_type": ApprovalRule.RuleType.POSITION_BASED,
            "required_approvals": 1,
            "required_positions": [
                CommitteeProfile.Position.SECRETARY,
            ],
        }
    if action_type == ApprovalRule.ActionType.CERTIFICATE_ISSUANCE:
        return {
            "name": "Certificate issuance approval",
            "rule_type": ApprovalRule.RuleType.SINGLE,
            "required_approvals": 1,
            "required_positions": [
                CommitteeProfile.Position.PRESIDENT,
                CommitteeProfile.Position.SECRETARY,
            ],
        }
    if action_type == ApprovalRule.ActionType.PUBLICATION_REVIEW:
        return {
            "name": "Publication Approval Rule",
            "rule_type": ApprovalRule.RuleType.MAJORITY,
            "required_approvals": 3,
            "required_positions": [
                CommitteeProfile.Position.PRESIDENT,
                CommitteeProfile.Position.DEPUTY_PRESIDENT,
                CommitteeProfile.Position.SECRETARY,
                CommitteeProfile.Position.FINANCE,
                CommitteeProfile.Position.ACCOUNTANT,
            ],
        }
    return {
        "name": "Membership majority approval",
        "rule_type": ApprovalRule.RuleType.MAJORITY,
        "required_approvals": 3,
        "required_positions": [],
    }


def get_active_rule(action_type: str) -> ApprovalRule:
    """Return or create the active rule for an action type."""
    rule = ApprovalRule.objects.filter(
        action_type=action_type,
        is_active=True,
    ).first()
    if rule is not None:
        return rule

    defaults = default_rule_definition(action_type)
    return ApprovalRule.objects.create(
        action_type=action_type,
        is_active=True,
        **defaults,
    )


def create_approval_request(
    *,
    target,
    requested_by=None,
    action_type: str = ApprovalRule.ActionType.GENERIC,
    rule: ApprovalRule | None = None,
) -> ApprovalRequest:
    """Create a generic approval request for any persisted model instance."""
    if target is None or not getattr(target, "pk", None):
        raise ValidationError("Approval target must be a saved model object.")

    selected_rule = rule or get_active_rule(action_type)
    content_type = ContentType.objects.get_for_model(
        target,
        for_concrete_model=False,
    )
    approval_request = ApprovalRequest.objects.create(
        rule=selected_rule,
        content_type=content_type,
        object_id=str(target.pk),
        requested_by=requested_by,
        action_type=action_type,
    )
    log_audit(
        approval_request=approval_request,
        action=ApprovalAuditTrail.Action.CREATED,
        actor=requested_by,
        metadata={"target": str(target.pk), "rule_id": str(selected_rule.pk)},
    )
    return approval_request


def active_committee_position(user) -> str:
    """Return a user's active committee position or super-admin marker."""
    if is_super_admin(user):
        return "super_admin"

    profile = (
        CommitteeProfile.objects.filter(user=user, is_active=True)
        .only("position")
        .first()
    )
    if profile is None:
        return ""
    return profile.position


def validate_voter_eligibility(rule: ApprovalRule, user) -> str:
    """Validate whether a user may vote under the supplied rule."""
    if is_super_admin(user):
        return "super_admin"

    if not is_committee_member(user):
        raise PermissionDenied("Only committee members may vote.")

    position = active_committee_position(user)
    if not position:
        raise PermissionDenied("A committee position is required to vote.")

    required_positions = set(rule.required_positions or [])
    if (
        required_positions
        and rule.rule_type
        in {
            ApprovalRule.RuleType.POSITION_BASED,
            ApprovalRule.RuleType.UNANIMOUS,
            ApprovalRule.RuleType.SINGLE,
        }
        and position not in required_positions
    ):
        raise PermissionDenied("This committee position cannot vote here.")

    return position


def log_audit(
    *,
    approval_request: ApprovalRequest,
    action: str,
    actor=None,
    metadata: dict[str, Any] | None = None,
) -> ApprovalAuditTrail:
    """Append an immutable approval audit event."""
    return ApprovalAuditTrail.objects.create(
        approval_request=approval_request,
        action=action,
        actor=actor,
        metadata=metadata or {},
    )


@transaction.atomic
def vote_submission_service(
    *,
    approval_request: ApprovalRequest,
    voter,
    decision: str,
    comments: str = "",
) -> ApprovalVote:
    """Submit a vote, enforce uniqueness, and resolve when rules pass."""
    locked_request = ApprovalRequest.objects.select_for_update().get(
        pk=approval_request.pk
    )
    if locked_request.status != ApprovalStatus.PENDING:
        raise ValidationError("Resolved approval requests cannot be voted on.")

    rule = locked_request.rule or get_active_rule(locked_request.action_type)
    position = validate_voter_eligibility(rule, voter)

    try:
        vote = ApprovalVote.objects.create(
            approval_request=locked_request,
            voter=voter,
            decision=decision,
            committee_position=position,
            comments=comments,
        )
    except IntegrityError as exc:
        raise ValidationError(
            "This user already voted on this request."
        ) from exc

    log_audit(
        approval_request=locked_request,
        action=ApprovalAuditTrail.Action.VOTED,
        actor=voter,
        metadata={
            "decision": decision,
            "committee_position": position,
        },
    )
    evaluation = evaluate_approval_status(locked_request)
    if evaluation.final_status:
        resolve_approval(
            approval_request=locked_request,
            final_status=evaluation.final_status,
            resolved_by=voter,
            reason=evaluation.reason,
        )
    return vote


def evaluate_approval_status(
    approval_request: ApprovalRequest,
) -> EvaluationResult:
    """Evaluate vote counts against the configured approval rule."""
    rule = approval_request.rule or get_active_rule(
        approval_request.action_type
    )
    votes = approval_request.votes.all()
    approve_votes = votes.filter(decision=ApprovalVote.Decision.APPROVE)
    reject_votes = votes.filter(decision=ApprovalVote.Decision.REJECT)
    abstain_votes = votes.filter(decision=ApprovalVote.Decision.ABSTAIN)

    approve_count = approve_votes.count()
    reject_count = reject_votes.count()
    abstain_count = abstain_votes.count()
    required = rule.required_approvals
    final_status = None
    reason = "Approval request remains pending."

    if rule.rule_type == ApprovalRule.RuleType.MAJORITY:
        if approve_count >= required:
            final_status = ApprovalStatus.APPROVED
            reason = "Required majority approval count reached."
        elif reject_count >= required:
            final_status = ApprovalStatus.REJECTED
            reason = "Required rejection count reached."

    elif rule.rule_type == ApprovalRule.RuleType.SINGLE:
        if approve_count >= 1:
            final_status = ApprovalStatus.APPROVED
            reason = "Single authorized approver approved."
        elif reject_count >= 1:
            final_status = ApprovalStatus.REJECTED
            reason = "Single authorized approver rejected."

    elif rule.rule_type in {
        ApprovalRule.RuleType.UNANIMOUS,
        ApprovalRule.RuleType.POSITION_BASED,
    }:
        required_positions = _required_positions(rule)
        approved_positions = set(
            approve_votes.exclude(
                committee_position="super_admin"
            ).values_list("committee_position", flat=True)
        )
        super_admin_approved = approve_votes.filter(
            committee_position="super_admin"
        ).exists()
        rejected_positions = set(
            reject_votes.exclude(committee_position="super_admin").values_list(
                "committee_position", flat=True
            )
        )
        if reject_count and (
            not required_positions
            or rejected_positions.intersection(required_positions)
        ):
            final_status = ApprovalStatus.REJECTED
            reason = "A required approver rejected the request."
        elif required_positions and required_positions.issubset(
            approved_positions
        ):
            final_status = ApprovalStatus.APPROVED
            reason = "All required positions approved."
        elif (
            required_positions
            and super_admin_approved
            and len(required_positions - approved_positions) <= 1
        ):
            final_status = ApprovalStatus.APPROVED
            reason = "Required positions approved with super-admin override."
        elif not required_positions and approve_count >= required:
            final_status = ApprovalStatus.APPROVED
            reason = "Configured approval count reached."

    return EvaluationResult(
        final_status=final_status,
        reason=reason,
        approve_count=approve_count,
        reject_count=reject_count,
        abstain_count=abstain_count,
        required_approvals=required,
    )


@transaction.atomic
def resolve_approval(
    *,
    approval_request: ApprovalRequest,
    final_status: str,
    resolved_by=None,
    reason: str = "",
) -> ApprovalOutcome:
    """Resolve an approval request and create its immutable outcome."""
    locked_request = ApprovalRequest.objects.select_for_update().get(
        pk=approval_request.pk
    )
    if locked_request.status != ApprovalStatus.PENDING:
        return locked_request.outcome

    locked_request.status = final_status
    locked_request.save(update_fields=["status", "updated_at"])
    outcome = ApprovalOutcome.objects.create(
        approval_request=locked_request,
        final_status=final_status,
        resolved_at=timezone.now(),
        resolved_by=resolved_by,
        outcome_reason=reason,
    )
    log_audit(
        approval_request=locked_request,
        action=ApprovalAuditTrail.Action.RESOLVED,
        actor=resolved_by,
        metadata={"final_status": final_status, "reason": reason},
    )
    apply_outcome_to_target(
        locked_request,
        final_status,
        resolved_by=resolved_by,
    )
    return outcome


def reject_request(
    *,
    approval_request: ApprovalRequest,
    rejected_by=None,
    reason: str = "",
) -> ApprovalOutcome:
    """Force reject a pending request through the same resolution path."""
    outcome = resolve_approval(
        approval_request=approval_request,
        final_status=ApprovalStatus.REJECTED,
        resolved_by=rejected_by,
        reason=reason or "Approval request rejected.",
    )
    log_audit(
        approval_request=approval_request,
        action=ApprovalAuditTrail.Action.REJECTED,
        actor=rejected_by,
        metadata={"reason": reason},
    )
    return outcome


def approval_vote_counts(approval_request: ApprovalRequest) -> dict[str, int]:
    """Return current vote counters for API serialization."""
    evaluation = evaluate_approval_status(approval_request)
    return {
        "approve": evaluation.approve_count,
        "reject": evaluation.reject_count,
        "abstain": evaluation.abstain_count,
        "required": evaluation.required_approvals,
    }


def user_can_view_request(user, approval_request: ApprovalRequest) -> bool:
    """Return whether a user can view a request."""
    if is_super_admin(user) or is_committee_member(user):
        return True
    if approval_request.requested_by_id == getattr(user, "id", None):
        return True

    target = approval_request.content_object
    return getattr(target, "user_id", None) == getattr(user, "id", None)


def _required_positions(rule: ApprovalRule) -> set[str]:
    if rule.required_positions:
        return {str(position) for position in rule.required_positions}

    if rule.rule_type == ApprovalRule.RuleType.UNANIMOUS:
        return set(
            CommitteeProfile.objects.filter(is_active=True).values_list(
                "position", flat=True
            )
        )
    return set()


def apply_outcome_to_target(
    approval_request: ApprovalRequest,
    final_status: str,
    resolved_by=None,
) -> None:
    """Apply a compatible final status to the target object when possible."""
    if (
        approval_request.action_type
        == ApprovalRule.ActionType.FINANCE_TRANSACTION
    ):
        return

    target = approval_request.content_object
    if target is None or not hasattr(target, "status"):
        return

    if (
        approval_request.action_type
        == ApprovalRule.ActionType.MEMBERSHIP_APPLICATION
    ):
        if final_status == ApprovalStatus.APPROVED:
            if target.status == MembershipStatus.ACTIVE:
                return

            target.status = MembershipStatus.APPROVED
            target.save(update_fields=["status", "updated_at"])

            from apps.members.services import activate_member_from_application

            activate_member_from_application(
                application=target,
                activated_by=resolved_by,
            )
            return

        if final_status == ApprovalStatus.REJECTED:
            target.status = MembershipStatus.REJECTED
            target.save(update_fields=["status", "updated_at"])
            return

    field = target._meta.get_field("status")
    allowed_values = {choice[0] for choice in getattr(field, "choices", [])}
    if allowed_values and final_status not in allowed_values:
        return

    target.status = final_status
    target.save(update_fields=["status", "updated_at"])
