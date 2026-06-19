from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.accounts.models import UserProfile
from apps.core.utils.permissions import is_committee_member, is_super_admin

from . import services

User = get_user_model()


def _related_or_none(instance, related_name):
    try:
        return getattr(instance, related_name)
    except ObjectDoesNotExist:
        return None


def _membership_identity(user) -> dict[str, object]:
    member = _related_or_none(user, "member")
    if member is None or getattr(member, "is_deleted", False):
        return {
            "is_member": False,
            "is_active_member": False,
            "member_id": None,
            "member_number": None,
            "membership_status": None,
            "membership_type": None,
            "membership_type_id": None,
            "membership_type_label": None,
            "member": None,
        }

    membership_type = getattr(member, "membership_type", None)
    membership_status = getattr(member, "status", None)
    membership_type_name = getattr(membership_type, "name", None)

    return {
        "is_member": True,
        "is_active_member": membership_status == "active",
        "member_id": str(member.id),
        "member_number": member.member_number,
        "membership_status": membership_status,
        "membership_type": membership_type_name,
        "membership_type_id": (
            str(membership_type.id) if membership_type else None
        ),
        "membership_type_label": membership_type_name,
        "member": {
            "id": str(member.id),
            "member_number": member.member_number,
            "status": membership_status,
            "is_active": membership_status == "active",
            "membership_type": membership_type_name,
            "membership_type_id": (
                str(membership_type.id) if membership_type else None
            ),
            "membership_type_label": membership_type_name,
            "join_date": member.join_date,
            "expiry_date": member.expiry_date,
        },
    }


def _committee_identity(user) -> dict[str, object]:
    committee_profile = _related_or_none(user, "committee_profile")
    if committee_profile is None:
        return {
            "committee_profile_id": None,
            "committee_position": None,
            "committee_position_label": None,
            "is_committee_active": False,
            "committee_profile": None,
        }

    return {
        "committee_profile_id": str(committee_profile.id),
        "committee_position": committee_profile.position,
        "committee_position_label": committee_profile.get_position_display(),
        "is_committee_active": committee_profile.is_active,
        "committee_profile": {
            "id": str(committee_profile.id),
            "position": committee_profile.position,
            "position_label": committee_profile.get_position_display(),
            "is_active": committee_profile.is_active,
            "appointed_at": committee_profile.appointed_at,
        },
    }


def build_user_identity(user) -> dict[str, object]:
    return {
        **_membership_identity(user),
        **_committee_identity(user),
    }


class UserIdentityFieldsMixin:
    def _identity_user(self, obj):
        return getattr(obj, "user", obj)

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation.update(
            build_user_identity(self._identity_user(instance))
        )
        return representation


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """SimpleJWT serializer that embeds the user's security stamp."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["security_stamp"] = str(user.security_stamp)
        token["email_verified"] = user.email_verified
        return token


class UserSummarySerializer(
    UserIdentityFieldsMixin, serializers.ModelSerializer
):
    """Safe user identity summary returned by auth endpoints."""

    first_name = serializers.CharField(
        source="profile.first_name", read_only=True
    )
    last_name = serializers.CharField(
        source="profile.last_name", read_only=True
    )
    is_super_admin = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()

    def get_is_super_admin(self, obj):
        return is_super_admin(self._identity_user(obj))

    def get_role(self, obj):
        user = self._identity_user(obj)
        if is_super_admin(user):
            return "super_admin"
        if is_committee_member(user):
            return "committee"
        if build_user_identity(user)["is_member"]:
            return "member"
        return "guest"

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "email_verified",
            "role",
            "is_committee_member",
            "is_superuser",
            "is_super_admin",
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


class ProfileSerializer(UserIdentityFieldsMixin, serializers.ModelSerializer):
    """Combined user/profile representation with safe writable fields."""

    id = serializers.UUIDField(source="user.id", read_only=True)
    user = serializers.SerializerMethodField()
    email = serializers.EmailField(source="user.email", read_only=True)
    email_verified = serializers.BooleanField(
        source="user.email_verified",
        read_only=True,
    )
    is_committee_member = serializers.BooleanField(
        source="user.is_committee_member",
        read_only=True,
    )
    is_mfa_enabled = serializers.BooleanField(
        source="user.is_mfa_enabled",
        read_only=True,
    )

    def get_user(self, obj):
        return UserSummarySerializer(self._identity_user(obj)).data

    class Meta:
        model = UserProfile
        fields = (
            "id",
            "user",
            "email",
            "email_verified",
            "is_committee_member",
            "is_mfa_enabled",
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
