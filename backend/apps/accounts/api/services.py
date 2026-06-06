from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode
from django.utils.http import urlsafe_base64_encode as b64encode
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import AccessLog, UserProfile

User = get_user_model()


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """Token generator invalidated once email verification changes."""

    def _make_hash_value(self, user, timestamp):
        return (
            f"{user.pk}{timestamp}{user.email_verified}"
            f"{user.security_stamp}{user.password}"
        )


email_verification_token_generator = EmailVerificationTokenGenerator()


@dataclass(frozen=True)
class TokenDelivery:
    """Represents a generated token package for non-email environments."""

    uid: str
    token: str
    delivered: bool


def _uid_for_user(user) -> str:
    return b64encode(force_bytes(user.pk))


def _user_from_uid(uid: str):
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
    except (TypeError, ValueError, OverflowError, ValidationError):
        return None
    return User.objects.filter(pk=user_id).first()


def _request_ip(request) -> str | None:
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _request_user_agent(request) -> str:
    return request.META.get("HTTP_USER_AGENT", "")


def generate_tokens_for_user(user) -> dict[str, str]:
    """Generate refresh/access tokens carrying the security stamp."""
    refresh = RefreshToken.for_user(user)
    refresh["security_stamp"] = str(user.security_stamp)
    access = refresh.access_token
    access["security_stamp"] = str(user.security_stamp)

    return {
        "access": str(access),
        "refresh": str(refresh),
    }


@transaction.atomic
def register_user(
    *,
    email: str,
    password: str,
    first_name: str = "",
    last_name: str = "",
) -> Any:
    """Create an inactive-verification user and update profile fields."""
    user = User.objects.create_user(
        email=email,
        password=password,
        email_verified=False,
    )
    UserProfile.objects.filter(user=user).update(
        first_name=first_name,
        last_name=last_name,
    )
    return user


def login_user(*, request, email: str, password: str) -> dict[str, Any]:
    """Authenticate a user by email, issue JWTs, and log the event."""
    user = authenticate(request=request, email=email, password=password)
    if user is None:
        AccessLog.objects.create(
            action=AccessLog.Action.LOGIN_FAILED,
            ip_address=_request_ip(request),
            user_agent=_request_user_agent(request),
            metadata={"email": email},
        )
        raise ValidationError("Invalid email or password.")

    if not user.is_active:
        raise ValidationError("This account is inactive.")

    user.last_login_ip = _request_ip(request)
    user.save(update_fields=["last_login_ip", "updated_at"])
    AccessLog.objects.create(
        user=user,
        action=AccessLog.Action.LOGIN,
        ip_address=_request_ip(request),
        user_agent=_request_user_agent(request),
    )

    return {
        "tokens": generate_tokens_for_user(user),
        "user": user,
    }


def logout_user(*, user, refresh_token: str, request=None) -> None:
    """Blacklist a refresh token and rotate the user's security stamp."""
    token = RefreshToken(refresh_token)
    try:
        token.blacklist()
    except (
        AttributeError,
        OutstandingToken.DoesNotExist,
        BlacklistedToken.DoesNotExist,
    ):
        pass

    user.rotate_security_stamp(save=True)
    AccessLog.objects.create(
        user=user,
        action=AccessLog.Action.LOGOUT,
        ip_address=_request_ip(request) if request else None,
        user_agent=_request_user_agent(request) if request else "",
    )


def request_password_reset(*, email: str) -> TokenDelivery | None:
    """Generate a password reset token package if the user exists."""
    user = User.objects.filter(
        email=User.objects.normalize_email(email)
    ).first()
    if user is None:
        return None

    return TokenDelivery(
        uid=_uid_for_user(user),
        token=PasswordResetTokenGenerator().make_token(user),
        delivered=False,
    )


def confirm_password_reset(*, uid: str, token: str, password: str) -> Any:
    """Validate a reset token, set a new password, and rotate sessions."""
    user = _user_from_uid(uid)
    generator = PasswordResetTokenGenerator()
    if user is None or not generator.check_token(user, token):
        raise ValidationError("Invalid or expired password reset token.")

    user.set_password(password)
    user.rotate_security_stamp(save=False)
    user.save(update_fields=["password", "security_stamp", "updated_at"])
    AccessLog.objects.create(user=user, action=AccessLog.Action.PASSWORD_RESET)
    return user


def request_email_verification(*, user) -> TokenDelivery:
    """Generate an email verification token package for a user."""
    return TokenDelivery(
        uid=_uid_for_user(user),
        token=email_verification_token_generator.make_token(user),
        delivered=False,
    )


def confirm_email_verification(*, uid: str, token: str):
    """Confirm a user's email verification token."""
    user = _user_from_uid(uid)
    if user is None or not email_verification_token_generator.check_token(
        user,
        token,
    ):
        raise ValidationError("Invalid or expired email verification token.")

    user.email_verified = True
    user.save(update_fields=["email_verified", "updated_at"])
    return user


def build_token_delivery_response(
    delivery: TokenDelivery | None,
) -> dict[str, Any]:
    """Return a safe token-delivery response for the current environment."""
    response: dict[str, Any] = {
        "delivered": bool(delivery and delivery.delivered),
        "message": "If the account exists, a token has been generated.",
    }
    if settings.DEBUG and delivery is not None:
        response["uid"] = delivery.uid
        response["token"] = delivery.token
    return response


def user_has_full_access(user) -> bool:
    """Future enforcement hook for email-verified-only workflows."""
    return bool(user and user.is_active and user.email_verified)
