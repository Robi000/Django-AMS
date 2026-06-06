from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.accounts.models import UserProfile

from . import services

User = get_user_model()


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """SimpleJWT serializer that embeds the user's security stamp."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["security_stamp"] = str(user.security_stamp)
        token["email_verified"] = user.email_verified
        return token


class UserSummarySerializer(serializers.ModelSerializer):
    """Safe user identity summary returned by auth endpoints."""

    first_name = serializers.CharField(
        source="profile.first_name", read_only=True
    )
    last_name = serializers.CharField(
        source="profile.last_name", read_only=True
    )

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "email_verified",
            "is_committee_member",
            "is_mfa_enabled",
            "first_name",
            "last_name",
        )
        read_only_fields = fields


class RegisterSerializer(serializers.Serializer):
    """Registration payload for email-only accounts."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)

    def validate_email(self, value):
        normalized_email = User.objects.normalize_email(value)
        if User.objects.filter(email=normalized_email).exists():
            raise serializers.ValidationError("A user with this email exists.")
        return normalized_email

    def create(self, validated_data):
        return services.register_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    """Email/password login payload."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        request = self.context["request"]
        try:
            return services.login_user(
                request=request,
                email=attrs["email"],
                password=attrs["password"],
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError(str(exc)) from exc


class LogoutSerializer(serializers.Serializer):
    """Refresh-token logout payload."""

    refresh = serializers.CharField()


class ProfileSerializer(serializers.ModelSerializer):
    """Combined user/profile representation with safe writable fields."""

    email = serializers.EmailField(source="user.email", read_only=True)
    email_verified = serializers.BooleanField(
        source="user.email_verified",
        read_only=True,
    )
    is_committee_member = serializers.BooleanField(
        source="user.is_committee_member",
        read_only=True,
    )

    class Meta:
        model = UserProfile
        fields = (
            "email",
            "email_verified",
            "is_committee_member",
            "first_name",
            "last_name",
            "phone_number",
            "address",
            "profile_picture",
            "professional_title",
            "bio",
        )


class PasswordResetRequestSerializer(serializers.Serializer):
    """Password reset request payload."""

    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Password reset confirmation payload."""

    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=8)


class EmailVerificationSendSerializer(serializers.Serializer):
    """Email verification send payload for authenticated users."""


class EmailVerificationConfirmSerializer(serializers.Serializer):
    """Email verification confirmation payload."""

    uid = serializers.CharField()
    token = serializers.CharField()
