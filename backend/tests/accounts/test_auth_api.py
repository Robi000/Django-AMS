from __future__ import annotations

import pytest
from django.conf import settings
from django.core.cache import cache
from django.urls import reverse

from apps.accounts.api import services
from apps.accounts.api.throttles import LoginThrottle
from apps.accounts.api.views import LoginView

pytestmark = [pytest.mark.django_db, pytest.mark.api]


def test_registration_login_refresh_and_logout_flow(api_client):
    register_response = api_client.post(
        reverse("auth_register", kwargs={"version": "v1"}),
        {
            "email": "qa-auth@example.com",
            "password": "StrongerPass123!",
            "first_name": "QA",
            "last_name": "User",
        },
        format="json",
    )
    duplicate_response = api_client.post(
        reverse("auth_register", kwargs={"version": "v1"}),
        {
            "email": "qa-auth@example.com",
            "password": "StrongerPass123!",
        },
        format="json",
    )
    login_response = api_client.post(
        reverse("auth_login", kwargs={"version": "v1"}),
        {"email": "qa-auth@example.com", "password": "StrongerPass123!"},
        format="json",
    )
    refresh_response = api_client.post(
        reverse("token_refresh", kwargs={"version": "v1"}),
        {"refresh": login_response.json()["refresh"]},
        format="json",
    )
    logout_refresh = refresh_response.json().get(
        "refresh",
        login_response.json()["refresh"],
    )
    logout_response = api_client.post(
        reverse("auth_logout", kwargs={"version": "v1"}),
        {"refresh": logout_refresh},
        format="json",
        HTTP_AUTHORIZATION=f"Bearer {login_response.json()['access']}",
    )

    assert register_response.status_code == 201
    assert duplicate_response.status_code == 400
    assert login_response.status_code == 200
    assert refresh_response.status_code == 200
    assert logout_response.status_code == 200


def test_invalid_and_inactive_login_are_rejected(api_client, inactive_user):
    invalid_response = api_client.post(
        reverse("auth_login", kwargs={"version": "v1"}),
        {"email": "missing@example.com", "password": "bad"},
        format="json",
    )
    inactive_response = api_client.post(
        reverse("auth_login", kwargs={"version": "v1"}),
        {"email": inactive_user.email, "password": "StrongerPass123!"},
        format="json",
    )

    assert invalid_response.status_code == 400
    assert inactive_response.status_code == 400


def test_jwt_obtain_pair_uses_email_credentials(api_client, user):
    response = api_client.post(
        reverse("token_obtain_pair", kwargs={"version": "v1"}),
        {"email": user.email, "password": "StrongerPass123!"},
        format="json",
    )

    assert response.status_code == 200
    assert response.json()["access"]
    assert response.json()["refresh"]


def test_logout_rotates_security_stamp(api_client, user):
    tokens = services.generate_tokens_for_user(user)
    original_stamp = user.security_stamp

    response = api_client.post(
        reverse("auth_logout", kwargs={"version": "v1"}),
        {"refresh": tokens["refresh"]},
        format="json",
        HTTP_AUTHORIZATION=f"Bearer {tokens['access']}",
    )
    user.refresh_from_db()

    assert response.status_code == 200
    assert user.security_stamp != original_stamp


def test_login_view_has_login_throttle_configured():
    cache.clear()
    throttle = LoginThrottle()

    assert LoginThrottle in LoginView.throttle_classes
    assert throttle.scope == "login"
    assert (
        throttle.get_rate()
        == settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["login"]
    )
