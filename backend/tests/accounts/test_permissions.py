from __future__ import annotations

import pytest
from django.core.exceptions import PermissionDenied
from django.urls import reverse

from apps.documents.models import DocumentVisibilityLevel
from apps.documents.services import AccessService, DocumentAccessAction
from tests.factories.documents_factories import DocumentFactory
from tests.factories.members_factories import MemberFactory

pytestmark = [pytest.mark.django_db, pytest.mark.security]


def test_members_can_only_list_own_membership_records(api_client):
    owned_member = MemberFactory()
    MemberFactory()
    api_client.force_authenticate(owned_member.user)

    response = api_client.get(reverse("member-list", kwargs={"version": "v1"}))

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["results"][0]["id"] == str(owned_member.id)


def test_committee_can_view_all_members(api_client, committee_user):
    MemberFactory()
    MemberFactory()
    api_client.force_authenticate(committee_user)

    response = api_client.get(reverse("member-list", kwargs={"version": "v1"}))

    assert response.status_code == 200
    assert response.json()["count"] == 2


def test_finance_dashboard_is_finance_restricted(
    api_client,
    committee_user,
    finance_user,
):
    api_client.force_authenticate(committee_user)
    denied = api_client.get(
        reverse("reports-dashboard-finance", kwargs={"version": "v1"})
    )

    api_client.force_authenticate(finance_user)
    allowed = api_client.get(
        reverse("reports-dashboard-finance", kwargs={"version": "v1"})
    )

    assert denied.status_code == 403
    assert allowed.status_code == 200


def test_document_visibility_blocks_unauthorized_user(user):
    document = DocumentFactory()
    document.access_rule.visibility_level = (
        DocumentVisibilityLevel.COMMITTEE_ONLY
    )
    document.access_rule.save()

    assert (
        AccessService.can_user_access_document(
            user,
            document,
            DocumentAccessAction.DOWNLOAD,
        )
        is False
    )
    with pytest.raises(PermissionDenied):
        AccessService.enforce(
            user=user,
            document=document,
            action=DocumentAccessAction.DOWNLOAD,
        )
