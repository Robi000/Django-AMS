from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import CommitteeProfile
from tests.factories.accounts_factories import (
    CommitteeUserFactory,
    UserFactory,
)


@pytest.fixture()
def user():
    """Regular active user."""
    return UserFactory()


@pytest.fixture()
def inactive_user():
    """Inactive user blocked from authentication-sensitive flows."""
    return UserFactory(is_active=False)


@pytest.fixture()
def president_user():
    """Active president committee user."""
    return CommitteeUserFactory(
        email="qa-president@example.com",
        committee_profile__position=CommitteeProfile.Position.PRESIDENT,
    )


@pytest.fixture()
def deputy_president_user():
    """Active deputy president committee user."""
    return CommitteeUserFactory(
        email="qa-deputy@example.com",
        committee_profile__position=CommitteeProfile.Position.DEPUTY_PRESIDENT,
    )


@pytest.fixture()
def secretary_user():
    """Active secretary committee user."""
    return CommitteeUserFactory(
        email="qa-secretary@example.com",
        committee_profile__position=CommitteeProfile.Position.SECRETARY,
    )


@pytest.fixture()
def finance_user():
    """Active finance committee user."""
    return CommitteeUserFactory(
        email="qa-finance@example.com",
        committee_profile__position=CommitteeProfile.Position.FINANCE,
    )


@pytest.fixture()
def accountant_user():
    """Active accountant committee user."""
    return CommitteeUserFactory(
        email="qa-accountant@example.com",
        committee_profile__position=CommitteeProfile.Position.ACCOUNTANT,
    )


@pytest.fixture()
def committee_user(secretary_user):
    """Default committee user for governance tests."""
    return secretary_user


@pytest.fixture()
def committee_users(
    president_user,
    deputy_president_user,
    secretary_user,
    finance_user,
    accountant_user,
):
    """All five fixed executive committee positions."""
    return [
        president_user,
        deputy_president_user,
        secretary_user,
        finance_user,
        accountant_user,
    ]


@pytest.fixture()
def jwt_client(user):
    """JWT-authenticated client using force authentication for API tests."""
    client = APIClient()
    client.force_authenticate(user)
    return client
