from __future__ import annotations

import pytest
from django.contrib import admin
from django.contrib.auth import authenticate, get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import (
    AccessLog,
    CommitteeProfile,
    User,
    UserDocument,
    UserProfile,
)


@pytest.mark.django_db
def test_email_authentication_works():
    user_model = get_user_model()
    user_model.objects.create_user(
        email="member@example.com",
        password="StrongerPass123!",
    )

    user = authenticate(
        email="member@example.com",
        password="StrongerPass123!",
    )

    assert user is not None
    assert user.email == "member@example.com"


@pytest.mark.django_db
def test_superuser_creation_sets_required_flags():
    user = User.objects.create_superuser(
        email="admin@example.com",
        password="StrongerPass123!",
    )

    assert user.is_staff is True
    assert user.is_superuser is True
    assert user.is_active is True
    assert user.check_password("StrongerPass123!")


@pytest.mark.django_db
def test_user_profile_auto_created_once():
    user = User.objects.create_user(
        email="profile@example.com",
        password="StrongerPass123!",
    )

    assert hasattr(user, "profile")
    assert UserProfile.objects.filter(user=user).count() == 1

    user.save()

    assert UserProfile.objects.filter(user=user).count() == 1


@pytest.mark.django_db
def test_committee_position_deactivates_previous_holder():
    first_user = User.objects.create_user(
        email="president-1@example.com",
        password="StrongerPass123!",
    )
    second_user = User.objects.create_user(
        email="president-2@example.com",
        password="StrongerPass123!",
    )

    first_profile = CommitteeProfile.objects.create(
        user=first_user,
        position=CommitteeProfile.Position.PRESIDENT,
        is_active=True,
    )
    second_profile = CommitteeProfile.objects.create(
        user=second_user,
        position=CommitteeProfile.Position.PRESIDENT,
        is_active=True,
    )

    first_profile.refresh_from_db()
    second_profile.refresh_from_db()
    first_user.refresh_from_db()
    second_user.refresh_from_db()

    assert first_profile.is_active is False
    assert second_profile.is_active is True
    assert first_user.is_committee_member is False
    assert second_user.is_committee_member is True
    assert (
        CommitteeProfile.objects.filter(
            position=CommitteeProfile.Position.PRESIDENT,
            is_active=True,
        ).count()
        == 1
    )


@pytest.mark.django_db
def test_committee_unique_constraint_blocks_duplicate_active_rows():
    first_user = User.objects.create_user(
        email="finance-1@example.com",
        password="StrongerPass123!",
    )
    second_user = User.objects.create_user(
        email="finance-2@example.com",
        password="StrongerPass123!",
    )
    CommitteeProfile.objects.create(
        user=first_user,
        position=CommitteeProfile.Position.FINANCE,
        is_active=True,
    )

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            CommitteeProfile.objects.bulk_create(
                [
                    CommitteeProfile(
                        user=second_user,
                        position=CommitteeProfile.Position.FINANCE,
                        is_active=True,
                        appointed_at=timezone.now(),
                    )
                ]
            )


@pytest.mark.django_db
def test_inactive_user_cannot_hold_active_committee_position():
    user = User.objects.create_user(
        email="inactive@example.com",
        password="StrongerPass123!",
        is_active=False,
    )
    profile = CommitteeProfile(
        user=user,
        position=CommitteeProfile.Position.SECRETARY,
        is_active=True,
    )

    with pytest.raises(ValidationError):
        profile.full_clean()


@pytest.mark.django_db
def test_user_deactivation_removes_committee_authority():
    user = User.objects.create_user(
        email="secretary@example.com",
        password="StrongerPass123!",
    )
    profile = CommitteeProfile.objects.create(
        user=user,
        position=CommitteeProfile.Position.SECRETARY,
        is_active=True,
    )

    user.is_active = False
    user.save(update_fields=["is_active"])

    profile.refresh_from_db()
    user.refresh_from_db()

    assert profile.is_active is False
    assert user.is_committee_member is False


@pytest.mark.django_db
def test_access_log_creation_is_append_only():
    user = User.objects.create_user(
        email="log@example.com",
        password="StrongerPass123!",
    )
    log = AccessLog.objects.create(
        user=user,
        action=AccessLog.Action.LOGIN,
        ip_address="127.0.0.1",
        user_agent="pytest",
        metadata={"source": "test"},
    )

    assert log.pk is not None

    log.user_agent = "changed"
    with pytest.raises(ValidationError):
        log.save()


@pytest.mark.django_db
def test_jwt_login_uses_email(client):
    User.objects.create_user(
        email="jwt@example.com",
        password="StrongerPass123!",
    )

    response = client.post(
        reverse("token_obtain_pair", kwargs={"version": "v1"}),
        {"email": "jwt@example.com", "password": "StrongerPass123!"},
        content_type="application/json",
    )

    assert response.status_code == 200
    assert response.json()["access"]


@pytest.mark.django_db
def test_accounts_models_registered_in_admin():
    assert User in admin.site._registry
    assert UserProfile in admin.site._registry
    assert CommitteeProfile in admin.site._registry
    assert AccessLog in admin.site._registry
    assert UserDocument in admin.site._registry
