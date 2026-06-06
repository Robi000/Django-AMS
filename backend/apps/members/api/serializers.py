from __future__ import annotations

from rest_framework import serializers

from apps.accounts.api.serializers import UserSummarySerializer
from apps.accounts.models import User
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

    display_name = serializers.CharField(
        source="get_name_display",
        read_only=True
    )

    class Meta:
        model = MembershipType
        fields = (
            "id",
            "name",
            "display_name",
            "fee_amount",
            "validity_period_months",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    # 🔥 CORE FIX: enforce DB constraint at API level
    def validate(self, attrs):
        """
        Prevent DB CHECK constraint violation BEFORE hitting database.
        """

        name = attrs.get("name", getattr(self.instance, "name", None))
        fee_amount = attrs.get("fee_amount", getattr(self.instance, "fee_amount", None))

        # Normalize for safety (avoid casing issues)
        if name:
            name = name.lower()

        # RULE 1: Honorary membership MUST be free
        if name == "honorary" and fee_amount not in (0, 0.0, None):
            raise serializers.ValidationError({
                "fee_amount": "Honorary membership must have a fee_amount of 0."
            })

        # RULE 2 (optional but recommended): prevent negative fees
        if fee_amount is not None and fee_amount < 0:
            raise serializers.ValidationError({
                "fee_amount": "Fee amount cannot be negative."
            })

        return attrs

    def create(self, validated_data):
        # Extra safety layer (defensive programming)
        if validated_data.get("name", "").lower() == "honorary":
            validated_data["fee_amount"] = 0

        return super().create(validated_data)

    def update(self, instance, validated_data):
        # Keep constraint safe during updates too
        name = validated_data.get("name", instance.name)

        if str(name).lower() == "honorary":
            validated_data["fee_amount"] = 0

        return super().update(instance, validated_data)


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
    membership_type_detail = MembershipTypeSerializer(
        source="membership_type", read_only=True
    )
    documents = MemberDocumentSerializer(many=True, read_only=True)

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
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "applicant",
            "status",
            "submitted_at",
            "documents",
            "created_at",
            "updated_at",
        )

    def create(self, validated_data):
        request = self.context["request"]
        return services.submit_membership_application(
            applicant=request.user,
            membership_type=validated_data["membership_type"],
            professional_background=validated_data.get(
                "professional_background", ""
            ),
            created_by=request.user,
        )
