from __future__ import annotations

import pytest
from django.test import override_settings
from django.urls import reverse

from apps.accounts.api import services
from apps.accounts.models import AccessLog, User


@pytest.mark.django_db
def test_register_api_creates_user_and_profile(client):
    response = client.post(
        reverse("auth_register", kwargs={"version": "v1"}),
        {
            "email": "new-user@example.com",
            "password": "StrongerPass123!",
            "first_name": "New",
            "last_name": "User",
        },
        content_type="application/json",
    )

    assert response.status_code == 201
    user = User.objects.get(email="new-user@example.com")
    assert user.check_password("StrongerPass123!")
    assert user.email_verified is False
    assert user.profile.first_name == "New"


@pytest.mark.django_db
def test_login_api_returns_tokens_and_logs_access(client):
    User.objects.create_user(
        email="login@example.com",
        password="StrongerPass123!",
    )

    response = client.post(
        reverse("auth_login", kwargs={"version": "v1"}),
        {"email": "login@example.com", "password": "StrongerPass123!"},
        content_type="application/json",
        HTTP_USER_AGENT="pytest-agent",
    )

    assert response.status_code == 200
    assert response.json()["access"]
    assert response.json()["refresh"]
    assert AccessLog.objects.filter(action=AccessLog.Action.LOGIN).exists()


@pytest.mark.django_db
def test_logout_rotates_security_stamp_and_invalidates_access_token(client):
    user = User.objects.create_user(
        email="logout@example.com",
        password="StrongerPass123!",
    )
    tokens = services.generate_tokens_for_user(user)
    original_stamp = user.security_stamp

    response = client.post(
        reverse("auth_logout", kwargs={"version": "v1"}),
        {"refresh": tokens["refresh"]},
        content_type="application/json",
        HTTP_AUTHORIZATION=f"Bearer {tokens['access']}",
    )

    assert response.status_code == 200
    user.refresh_from_db()
    assert user.security_stamp != original_stamp

    profile_response = client.get(
        reverse("auth_profile", kwargs={"version": "v1"}),
        HTTP_AUTHORIZATION=f"Bearer {tokens['access']}",
    )

    assert profile_response.status_code == 401


@pytest.mark.django_db
@override_settings(DEBUG=True)
def test_password_reset_flow(client):
    user = User.objects.create_user(
        email="reset@example.com",
        password="OldStrongPass123!",
    )

    request_response = client.post(
        reverse("password_reset_request", kwargs={"version": "v1"}),
        {"email": "reset@example.com"},
        content_type="application/json",
    )

    assert request_response.status_code == 200
    payload = request_response.json()
    assert payload["uid"]
    assert payload["token"]

    confirm_response = client.post(
        reverse("password_reset_confirm", kwargs={"version": "v1"}),
        {
            "uid": payload["uid"],
            "token": payload["token"],
            "password": "NewStrongPass123!",
        },
        content_type="application/json",
    )

    assert confirm_response.status_code == 200
    user.refresh_from_db()
    assert user.check_password("NewStrongPass123!")


@pytest.mark.django_db
@override_settings(DEBUG=True)
def test_email_verification_flow(client):
    user = User.objects.create_user(
        email="verify@example.com",
        password="StrongerPass123!",
    )
    tokens = services.generate_tokens_for_user(user)

    send_response = client.post(
        reverse("email_verification_send", kwargs={"version": "v1"}),
        {},
        content_type="application/json",
        HTTP_AUTHORIZATION=f"Bearer {tokens['access']}",
    )

    assert send_response.status_code == 200
    payload = send_response.json()

    confirm_response = client.post(
        reverse("email_verification_confirm", kwargs={"version": "v1"}),
        {"uid": payload["uid"], "token": payload["token"]},
        content_type="application/json",
    )

    assert confirm_response.status_code == 200
    user.refresh_from_db()
    assert user.email_verified is True


@pytest.mark.django_db
def test_profile_api_updates_profile_only(client):
    user = User.objects.create_user(
        email="profile-api@example.com",
        password="StrongerPass123!",
    )
    tokens = services.generate_tokens_for_user(user)

    response = client.put(
        reverse("auth_profile", kwargs={"version": "v1"}),
        {"first_name": "Updated", "professional_title": "Researcher"},
        content_type="application/json",
        HTTP_AUTHORIZATION=f"Bearer {tokens['access']}",
    )

    assert response.status_code == 200
    user.profile.refresh_from_db()
    assert user.profile.first_name == "Updated"
    assert user.profile.professional_title == "Researcher"
