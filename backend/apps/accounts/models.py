from __future__ import annotations

import uuid
from typing import Any

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.choices import DocumentStatus
from apps.core.models import (
    AuditModel,
    TimeStampedModel,
    UUIDPrimaryKeyModel,
)
from apps.core.utils.files import (
    member_document_upload_path,
    profile_upload_path,
)
from apps.core.utils.identifiers import generate_document_number
from apps.core.utils.permissions import (
    is_committee_member,
    is_super_admin,
)
from apps.core.validators import (
    validate_document_extension,
    validate_file_extension,
    validate_file_size,
    validate_image_extension,
    validate_safe_upload_name,
)


class UserManager(BaseUserManager):
    """Manager for the email-only custom user model."""

    use_in_migrations = True

    def create_user(
        self,
        email: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> "User":
        """Create a regular user using email as the login identifier."""
        if not email:
            raise ValueError("The email field is required.")

        normalized_email = self.normalize_email(email)
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("is_committee_member", False)
        extra_fields.setdefault("is_mfa_enabled", False)

        user = self.model(email=normalized_email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        password: str,
        **extra_fields: Any,
    ) -> "User":
        """Create a superuser with staff and superuser privileges."""
        if not password:
            raise ValueError("Superusers must have a password.")

        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_committee_member", False)
        extra_fields.setdefault("is_mfa_enabled", False)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superusers must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superusers must have is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


class User(
    UUIDPrimaryKeyModel,
    TimeStampedModel,
    AbstractBaseUser,
    PermissionsMixin,
):
    """Email-only user identity for authentication and governance."""

    email = models.EmailField(
        _("email address"),
        unique=True,
        db_index=True,
    )
    is_active = models.BooleanField(default=True, db_index=True)
    is_staff = models.BooleanField(default=False, db_index=True)
    is_committee_member = models.BooleanField(default=False, db_index=True)
    is_mfa_enabled = models.BooleanField(default=False)
    email_verified = models.BooleanField(default=False, db_index=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    security_stamp = models.UUIDField(default=uuid.uuid4, editable=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []
    EMAIL_FIELD = "email"

    class Meta:
        ordering = ["email"]
        verbose_name = "user"
        verbose_name_plural = "users"
        indexes = [
            models.Index(fields=["email"], name="accounts_user_email_idx"),
            models.Index(
                fields=["is_active", "is_staff"],
                name="accounts_user_active_staff_idx",
            ),
        ]

    def __str__(self) -> str:
        """Return the primary login identifier."""
        return self.email

    def get_full_name(self) -> str:
        """Return the user's profile name when available."""
        profile = getattr(self, "profile", None)
        if profile is None:
            return self.email

        full_name = f"{profile.first_name} {profile.last_name}".strip()
        return full_name or self.email

    def get_short_name(self) -> str:
        """Return the first profile name or email as a fallback."""
        profile = getattr(self, "profile", None)
        if profile and profile.first_name:
            return profile.first_name
        return self.email

    def rotate_security_stamp(self, save: bool = True) -> uuid.UUID:
        """Rotate the session invalidation stamp for future auth flows."""
        self.security_stamp = uuid.uuid4()
        if save:
            self.save(update_fields=["security_stamp", "updated_at"])
        return self.security_stamp

    @property
    def has_governance_access(self) -> bool:
        """Return whether the user can access governance features."""
        return is_super_admin(self) or is_committee_member(self)


class UserProfile(UUIDPrimaryKeyModel, TimeStampedModel, AuditModel):
    """Human profile data attached to one user identity."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    phone_number = models.CharField(max_length=32, blank=True)
    address = models.TextField(blank=True)
    profile_picture = models.ImageField(
        upload_to=profile_upload_path,
        validators=[
            validate_file_size,
            validate_safe_upload_name,
            validate_image_extension,
        ],
        blank=True,
    )
    professional_title = models.CharField(max_length=150, blank=True)
    bio = models.TextField(blank=True)

    class Meta:
        ordering = ["user__email"]
        indexes = [
            models.Index(
                fields=["first_name", "last_name"],
                name="accounts_profile_name_idx",
            ),
        ]

    def __str__(self) -> str:
        """Return a readable profile label."""
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name or str(self.user)


class CommitteeProfile(UUIDPrimaryKeyModel, TimeStampedModel, AuditModel):
    """Governance role held by a user in the fixed committee structure."""

    class Position(models.TextChoices):
        PRESIDENT = "president", "President"
        DEPUTY_PRESIDENT = "deputy_president", "Deputy President"
        SECRETARY = "secretary", "Secretary"
        FINANCE = "finance", "Finance"
        ACCOUNTANT = "accountant", "Accountant"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="committee_profile",
    )
    position = models.CharField(max_length=32, choices=Position.choices)
    is_active = models.BooleanField(default=True, db_index=True)
    appointed_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["position", "user__email"]
        constraints = [
            models.UniqueConstraint(
                fields=["position"],
                condition=Q(is_active=True),
                name="accounts_unique_active_committee_position",
            ),
        ]
        indexes = [
            models.Index(
                fields=["position", "is_active"],
                name="acc_committee_pos_idx",
            ),
            models.Index(
                fields=["user", "is_active"],
                name="acc_committee_user_idx",
            ),
        ]

    def __str__(self) -> str:
        """Return a readable governance role label."""
        return f"{self.user} - {self.get_position_display()}"

    def clean(self) -> None:
        """Validate committee profile state before persistence."""
        super().clean()

        if self.is_active and self.user_id:
            user_is_active = getattr(self.user, "is_active", True)
            if not user_is_active:
                raise ValidationError(
                    {
                        "user": (
                            "Inactive users cannot hold an active "
                            "committee position."
                        )
                    }
                )

        if self.is_active and not self.appointed_at:
            raise ValidationError(
                {"appointed_at": "Active committee profiles need a date."}
            )

    def deactivate_conflicting_profiles(self) -> int:
        """Deactivate any other active holder of this fixed position."""
        if not self.is_active or not self.position:
            return 0

        queryset = CommitteeProfile.objects.filter(
            position=self.position,
            is_active=True,
        )
        if self.pk:
            queryset = queryset.exclude(pk=self.pk)

        affected_user_ids = list(queryset.values_list("user_id", flat=True))
        updated_count = queryset.update(
            is_active=False,
            updated_at=timezone.now(),
        )
        if affected_user_ids:
            User.objects.filter(pk__in=affected_user_ids).update(
                is_committee_member=False
            )
        return updated_count

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Persist inside a transaction to protect governance constraints."""
        with transaction.atomic():
            super().save(*args, **kwargs)


class AccessLog(UUIDPrimaryKeyModel):
    """Append-only authentication and security audit event."""

    class Action(models.TextChoices):
        LOGIN = "login", "Login"
        LOGOUT = "logout", "Logout"
        LOGIN_FAILED = "login_failed", "Login Failed"
        PASSWORD_CHANGE = "password_change", "Password Change"
        PASSWORD_RESET = "password_reset", "Password Reset"
        MFA_ENABLED = "mfa_enabled", "MFA Enabled"
        MFA_DISABLED = "mfa_disabled", "MFA Disabled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="access_logs",
    )
    action = models.CharField(max_length=32, choices=Action.choices)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(
                fields=["user", "timestamp"],
                name="accounts_access_user_time_idx",
            ),
            models.Index(
                fields=["action", "timestamp"],
                name="acc_access_action_idx",
            ),
        ]

    def __str__(self) -> str:
        """Return a readable access log label."""
        return f"{self.action} at {self.timestamp.isoformat()}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Prevent updates after the audit event has been created."""
        if self.pk and not self._state.adding:
            raise ValidationError("Access logs are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> None:
        """Prevent deletion through model-level APIs."""
        raise ValidationError("Access logs are immutable.")


class UserDocument(UUIDPrimaryKeyModel, TimeStampedModel, AuditModel):
    """Private identity-related document attached to a user."""

    document_number = models.CharField(
        max_length=32,
        unique=True,
        editable=False,
        default=generate_document_number,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="identity_documents",
        db_index=True,
    )
    document_type = models.CharField(max_length=100)
    status = models.CharField(
        max_length=16,
        choices=DocumentStatus.choices,
        default=DocumentStatus.DRAFT,
        db_index=True,
    )
    file = models.FileField(
        upload_to=member_document_upload_path,
        validators=[
            validate_file_size,
            validate_safe_upload_name,
            validate_file_extension,
            validate_document_extension,
        ],
    )
    uploaded_at = models.DateTimeField(auto_now_add=True, db_index=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_identity_documents",
    )
    is_verified = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(
                fields=["user", "uploaded_at"],
                name="accounts_doc_user_uploaded_idx",
            ),
            models.Index(
                fields=["document_type", "is_verified"],
                name="accounts_doc_type_verified_idx",
            ),
        ]

    def __str__(self) -> str:
        """Return a readable document label."""
        return f"{self.document_type} for {self.user}"
