from __future__ import annotations

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

pytest_plugins = [
    "tests.fixtures.auth",
    "tests.fixtures.permissions",
    "tests.fixtures.approvals",
    "tests.fixtures.finance",
]


@pytest.fixture(autouse=True)
def clear_test_cache():
    """Keep cache-backed dashboards isolated between tests."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture()
def api_client() -> APIClient:
    """Return an unauthenticated DRF API client."""
    return APIClient()


@pytest.fixture()
def auth_client(api_client: APIClient, user):
    """Return an API client authenticated as a regular user."""
    api_client.force_authenticate(user)
    return api_client


@pytest.fixture()
def committee_client(api_client: APIClient, committee_user):
    """Return an API client authenticated as a committee user."""
    api_client.force_authenticate(committee_user)
    return api_client


@pytest.fixture()
def finance_client(api_client: APIClient, finance_user):
    """Return an API client authenticated as the finance committee user."""
    api_client.force_authenticate(finance_user)
    return api_client
