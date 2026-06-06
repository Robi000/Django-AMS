from __future__ import annotations

from rest_framework import serializers

from apps.accounts.api.serializers import UserSummarySerializer
from apps.approvals import services
from apps.approvals.models import (
    ApprovalAuditTrail,
    ApprovalOutcome,
    ApprovalRequest,
    ApprovalRule,
    ApprovalVote,
)


class ApprovalRuleSerializer(serializers.ModelSerializer):
    """Serializer for approval rule metadata."""

    class Meta:
        model = ApprovalRule
        fields = (
            "id",
            "name",
            "action_type",
            "rule_type",
            "required_approvals",
            "required_positions",
            "is_active",
        )
        read_only_fields = fields


class ApprovalVoteSerializer(serializers.ModelSerializer):
    """Read-only vote representation."""

    voter = UserSummarySerializer(read_only=True)

    class Meta:
        model = ApprovalVote
        fields = (
            "id",
            "approval_request",
            "voter",
            "decision",
            "committee_position",
            "comments",
            "timestamp",
        )
        read_only_fields = fields


class ApprovalOutcomeSerializer(serializers.ModelSerializer):
    """Read-only final approval outcome representation."""

    resolved_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = ApprovalOutcome
        fields = (
            "id",
            "final_status",
            "resolved_at",
            "resolved_by",
            "outcome_reason",
        )
        read_only_fields = fields


class ApprovalRequestSerializer(serializers.ModelSerializer):
    """Approval request representation with current vote state."""

    requested_by = UserSummarySerializer(read_only=True)
    rule = ApprovalRuleSerializer(read_only=True)
    votes = ApprovalVoteSerializer(many=True, read_only=True)
    outcome = ApprovalOutcomeSerializer(read_only=True)
    vote_counts = serializers.SerializerMethodField()
    target_label = serializers.SerializerMethodField()
    rule_type = serializers.CharField(source="rule.rule_type", read_only=True)

    class Meta:
        model = ApprovalRequest
        fields = (
            "id",
            "action_type",
            "status",
            "requested_by",
            "content_type",
            "object_id",
            "target_label",
            "rule",
            "rule_type",
            "vote_counts",
            "votes",
            "outcome",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_vote_counts(self, obj) -> dict[str, int]:
        return services.approval_vote_counts(obj)

    def get_target_label(self, obj) -> str:
        return str(obj.content_object)


class VoteSubmissionSerializer(serializers.Serializer):
    """Vote submission payload validated before service execution."""

    approval_request = serializers.PrimaryKeyRelatedField(
        queryset=ApprovalRequest.objects.all()
    )
    decision = serializers.ChoiceField(choices=ApprovalVote.Decision.choices)
    comments = serializers.CharField(required=False, allow_blank=True)

    def validate_approval_request(self, value):
        request = self.context["request"]
        if not services.user_can_view_request(request.user, value):
            raise serializers.ValidationError(
                "You cannot access this approval request."
            )
        return value

    def create(self, validated_data):
        request = self.context["request"]
        return services.vote_submission_service(
            approval_request=validated_data["approval_request"],
            voter=request.user,
            decision=validated_data["decision"],
            comments=validated_data.get("comments", ""),
        )


class ApprovalAuditTrailSerializer(serializers.ModelSerializer):
    """Read-only audit event representation."""

    actor = UserSummarySerializer(read_only=True)

    class Meta:
        model = ApprovalAuditTrail
        fields = (
            "id",
            "approval_request",
            "action",
            "actor",
            "timestamp",
            "metadata",
        )
        read_only_fields = fields
