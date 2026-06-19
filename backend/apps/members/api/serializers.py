from __future__ import annotations

from django.core.exceptions import ObjectDoesNotExist
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.api.serializers import UserSummarySerializer
from apps.accounts.models import User
from apps.approvals import services as approval_services
from apps.core.choices import ApprovalStatus
from apps.core.utils.permissions import is_committee_member, is_super_admin
from apps.members import services
from apps.members.models import (
    Member,
    MemberDocument,
    MembershipApplication,
    MembershipRenewal,
    MembershipStatusHistory,
    MembershipType,
)





class MembershipTypeSerializer(serializers.ModelSerializer):
    """Membership type representation and safe admin write payload."""

    class Meta:
        model = MembershipType
        fields = (
            "id",
            "name",
            "description",
            "fee_amount",
            "validity_period_months",
            "requires_payment",
            "display_order",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate(self, attrs):
        """Validate database-driven membership type configuration."""
        name = attrs.get("name", getattr(self.instance, "name", None))
        fee_amount = attrs.get(
            "fee_amount",
            getattr(self.instance, "fee_amount", None),
        )
        validity_period_months = attrs.get(
            "validity_period_months",
            getattr(self.instance, "validity_period_months", None),
        )
        display_order = attrs.get(
            "display_order",
            getattr(self.instance, "display_order", None),
        )
        requires_payment = attrs.get(
            "requires_payment",
            getattr(self.instance, "requires_payment", True),
        )

        if not name or not str(name).strip():
            raise serializers.ValidationError({
                "name": "Membership type name is required."
            })

        attrs["name"] = str(name).strip()

        if fee_amount is not None and fee_amount < 0:
            raise serializers.ValidationError({
                "fee_amount": "Fee amount cannot be negative."
            })

        if validity_period_months is not None and validity_period_months < 1:
            raise serializers.ValidationError({
                "validity_period_months": "Validity period must be greater than zero."
            })

        if display_order is not None and display_order < 0:
            raise serializers.ValidationError({
                "display_order": "Display order cannot be negative."
            })

        if requires_payment is False:
            attrs["fee_amount"] = 0

        return attrs


class MemberDocumentSerializer(serializers.ModelSerializer):
    """Serializer for membership documents without public exposure flags."""

    class Meta:
        model = MemberDocument
        fields = (
            "id",
            "member",
            "application",
            "document_type",
            "file",
            "verified_status",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "verified_status",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        request = self.context.get("request")
        member = attrs.get("member") or getattr(self.instance, "member", None)
        application = attrs.get("application") or getattr(
            self.instance, "application", None
        )
        if member is None and application is None:
            raise serializers.ValidationError(
                "A member or application reference is required."
            )

        if request is None:
            return attrs

        user = request.user
        if is_super_admin(user) or is_committee_member(user):
            return attrs

        if member is not None and member.user_id == user.id:
            return attrs
        if application is not None and application.applicant_id == user.id:
            return attrs

        raise serializers.ValidationError(
            "You cannot attach documents to another user's records."
        )


class MembershipStatusHistorySerializer(serializers.ModelSerializer):
    """Read-only serializer for immutable membership status history."""

    changed_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = MembershipStatusHistory
        fields = (
            "id",
            "previous_status",
            "new_status",
            "changed_by",
            "timestamp",
            "reason",
        )
        read_only_fields = fields


class MembershipRenewalSerializer(serializers.ModelSerializer):
    """Renewal serializer with service-layer create behavior."""

    class Meta:
        model = MembershipRenewal
        fields = (
            "id",
            "member",
            "renewal_period",
            "period_start",
            "period_end",
            "amount_due",
            "payment_status",
            "renewal_status",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "renewal_period",
            "period_start",
            "period_end",
            "amount_due",
            "renewal_status",
            "created_at",
            "updated_at",
        )


class MemberSerializer(serializers.ModelSerializer):
    """Member representation with nested identity, documents, and renewals."""

    user = UserSummarySerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source="user",
        write_only=True,
        required=False,
    )
    membership_type_detail = MembershipTypeSerializer(
        source="membership_type", read_only=True
    )
    documents = MemberDocumentSerializer(many=True, read_only=True)
    renewals = MembershipRenewalSerializer(many=True, read_only=True)
    status_history = MembershipStatusHistorySerializer(
        many=True, read_only=True
    )

    class Meta:
        model = Member
        fields = (
            "id",
            "user",
            "user_id",
            "member_number",
            "membership_type",
            "membership_type_detail",
            "join_date",
            "status",
            "expiry_date",
            "payment_status",
            "documents",
            "renewals",
            "status_history",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "user",
            "member_number",
            "status",
            "payment_status",
            "documents",
            "renewals",
            "status_history",
            "created_at",
            "updated_at",
        )


class MembershipApplicationSerializer(serializers.ModelSerializer):
    """Application serializer; creation is delegated to membership services."""

    applicant = UserSummarySerializer(read_only=True)
    membership_type = serializers.PrimaryKeyRelatedField(
        queryset=MembershipType.objects.filter(is_active=True).order_by(
            "display_order",
            "name",
        )
    )
    membership_type_detail = MembershipTypeSerializer(
        source="membership_type", read_only=True
    )
    documents = MemberDocumentSerializer(many=True, read_only=True)
    approval_request = serializers.SerializerMethodField()
    approval_request_id = serializers.SerializerMethodField()
    approval_status = serializers.SerializerMethodField()
    approval_vote_counts = serializers.SerializerMethodField()
    approval_votes = serializers.SerializerMethodField()
    approval_outcome = serializers.SerializerMethodField()
    can_reapply = serializers.SerializerMethodField()
    reapply_available_at = serializers.SerializerMethodField()

    class Meta:
        model = MembershipApplication
        fields = (
            "id",
            "applicant",
            "membership_type",
            "membership_type_detail",
            "status",
            "professional_background",
            "submitted_at",
            "documents",
            "approval_request",
            "approval_request_id",
            "approval_status",
            "approval_vote_counts",
            "approval_votes",
            "approval_outcome",
            "can_reapply",
            "reapply_available_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "applicant",
            "status",
            "submitted_at",
            "documents",
            "approval_request",
            "approval_request_id",
            "approval_status",
            "approval_vote_counts",
            "approval_votes",
            "approval_outcome",
            "can_reapply",
            "reapply_available_at",
            "created_at",
            "updated_at",
        )

    def _get_current_approval_request(self, obj):
        approval_requests = list(obj.approval_requests.all())

        if not approval_requests:
            return None

        for approval_request in approval_requests:
            if approval_request.status == ApprovalStatus.PENDING:
                return approval_request

        return approval_requests[0]

    def get_approval_request(self, obj):
        approval_request = self._get_current_approval_request(obj)
        return str(approval_request.id) if approval_request else None

    def get_approval_request_id(self, obj):
        return self.get_approval_request(obj)

    def get_approval_status(self, obj):
        approval_request = self._get_current_approval_request(obj)
        return approval_request.status if approval_request else None

    def get_approval_vote_counts(self, obj):
        approval_request = self._get_current_approval_request(obj)
        if approval_request is None:
            return None
        return approval_services.approval_vote_counts(approval_request)

    def get_approval_votes(self, obj):
        approval_request = self._get_current_approval_request(obj)
        if approval_request is None:
            return []

        return [
            {
                "id": str(vote.id),
                "decision": vote.decision,
                "committee_position": vote.committee_position,
                "comments": vote.comments,
                "timestamp": vote.timestamp,
                "voter": UserSummarySerializer(vote.voter).data,
            }
            for vote in approval_request.votes.select_related(
                "voter",
                "voter__profile",
            ).all()
        ]

    def get_approval_outcome(self, obj):
        approval_request = self._get_current_approval_request(obj)
        if approval_request is None:
            return None

        try:
            outcome = approval_request.outcome
        except ObjectDoesNotExist:
            return None

        return {
            "id": str(outcome.id),
            "final_status": outcome.final_status,
            "resolved_at": outcome.resolved_at,
            "resolved_by": (
                UserSummarySerializer(outcome.resolved_by).data
                if outcome.resolved_by
                else None
            ),
            "outcome_reason": outcome.outcome_reason,
        }

    def get_can_reapply(self, obj):
        return services.can_reapply_after_rejection(obj)

    def get_reapply_available_at(self, obj):
        available_at = services.reapplication_available_at(obj)
        return available_at

    def create(self, validated_data):
        request = self.context["request"]
        try:
            return services.submit_membership_application(
                applicant=request.user,
                membership_type=validated_data["membership_type"],
                professional_background=validated_data.get(
                    "professional_background", ""
                ),
                created_by=request.user,
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
