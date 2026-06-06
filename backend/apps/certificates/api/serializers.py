from __future__ import annotations

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from apps.accounts.api.serializers import UserSummarySerializer
from apps.certificates.models import (
    Certificate,
    CertificateAuditLog,
    CertificateRevocation,
    CertificateVerificationLog,
)

User = get_user_model()


class CertificateSerializer(serializers.ModelSerializer):
    """Internal certificate representation for committee and owners."""

    user = UserSummarySerializer(read_only=True)
    issued_by = UserSummarySerializer(read_only=True)
    member_number = serializers.CharField(
        source="member.member_number",
        read_only=True,
        allow_null=True,
    )
    qr_image_url = serializers.SerializerMethodField()
    effective_status = serializers.CharField(read_only=True)
    is_valid = serializers.BooleanField(read_only=True)

    class Meta:
        model = Certificate
        fields = (
            "id",
            "certificate_code",
            "user",
            "member_number",
            "full_name",
            "certificate_title",
            "issued_for",
            "issued_date",
            "expiry_date",
            "status",
            "effective_status",
            "is_valid",
            "qr_image_url",
            "issued_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_qr_image_url(self, obj: Certificate) -> str:
        """Return an absolute QR image URL when the file exists."""
        if not obj.qr_image:
            return ""
        request = self.context.get("request")
        if request is None:
            return obj.qr_image.url
        return request.build_absolute_uri(obj.qr_image.url)


class CertificateIssueSerializer(serializers.Serializer):
    """Committee certificate issuance payload."""

    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(is_active=True),
        source="user",
        write_only=True,
    )
    certificate_title = serializers.CharField(max_length=255)
    issued_for = serializers.CharField()
    expiry_date = serializers.DateTimeField(required=False, allow_null=True)

    def validate_expiry_date(self, value):
        """Reject already-expired certificate issuance payloads."""
        if value and value <= timezone.now():
            raise serializers.ValidationError(
                "Expiry date must be in the future."
            )
        return value


class CertificateRevokeSerializer(serializers.Serializer):
    """Committee certificate revocation payload."""

    reason = serializers.CharField()


class PublicCertificateVerificationSerializer(serializers.Serializer):
    """Safe public certificate verification response."""

    certificate_code = serializers.CharField(allow_blank=True)
    full_name = serializers.CharField(allow_blank=True)
    certificate_title = serializers.CharField(allow_blank=True)
    issued_for = serializers.CharField(allow_blank=True)
    issued_date = serializers.DateTimeField(allow_null=True)
    expiry_date = serializers.DateTimeField(allow_null=True)
    status = serializers.CharField()
    is_valid = serializers.BooleanField()
    verification_result = serializers.CharField()


class CertificateVerificationLogSerializer(serializers.ModelSerializer):
    """Read-only verification audit event representation."""

    class Meta:
        model = CertificateVerificationLog
        fields = (
            "id",
            "certificate",
            "accessed_at",
            "ip_address",
            "user_agent",
            "verification_result",
        )
        read_only_fields = fields


class CertificateRevocationSerializer(serializers.ModelSerializer):
    """Read-only certificate revocation representation."""

    revoked_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = CertificateRevocation
        fields = (
            "id",
            "certificate",
            "revoked_by",
            "reason",
            "revoked_at",
        )
        read_only_fields = fields


class CertificateAuditLogSerializer(serializers.ModelSerializer):
    """Read-only certificate lifecycle audit event representation."""

    actor = UserSummarySerializer(read_only=True)

    class Meta:
        model = CertificateAuditLog
        fields = (
            "id",
            "certificate",
            "action",
            "actor",
            "timestamp",
            "metadata",
        )
        read_only_fields = fields
