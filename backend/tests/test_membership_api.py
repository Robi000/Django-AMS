from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CommitteeProfile, User
from apps.core.choices import MembershipStatus
from apps.members.models import Member, MembershipApplication, MembershipType


@pytest.fixture()
def api_client():
    return APIClient()


@pytest.fixture()
def membership_type():
    return MembershipType.objects.create(
        name=MembershipType.Type.REGULAR,
        fee_amount=Decimal("100.00"),
        validity_period_months=12,
    )


def create_user(email: str) -> User:
    return User.objects.create_user(email=email, password="StrongerPass123!")


def make_committee_user(email: str) -> User:
    user = create_user(email)
    CommitteeProfile.objects.create(
        user=user,
        position=CommitteeProfile.Position.SECRETARY,
    )
    user.refresh_from_db()
    return user


@pytest.mark.django_db
def test_member_list_is_scoped_to_owner(api_client, membership_type):
    owner = create_user("member-owner@example.com")
    other = create_user("member-other@example.com")
    Member.objects.create(
        user=owner,
        membership_type=membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )
    Member.objects.create(
        user=other,
        membership_type=membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )

    api_client.force_authenticate(owner)
    response = api_client.get(reverse("member-list", kwargs={"version": "v1"}))

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["results"][0]["user"]["email"] == owner.email


@pytest.mark.django_db
def test_committee_member_can_view_all_members(api_client, membership_type):
    first = create_user("member-first@example.com")
    second = create_user("member-second@example.com")
    committee = make_committee_user("committee-members@example.com")
    Member.objects.create(
        user=first,
        membership_type=membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )
    Member.objects.create(
        user=second,
        membership_type=membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )

    api_client.force_authenticate(committee)
    response = api_client.get(reverse("member-list", kwargs={"version": "v1"}))

    assert response.status_code == 200
    assert response.json()["count"] == 2


@pytest.mark.django_db
def test_member_filtering_by_status(api_client, membership_type):
    committee = make_committee_user("committee-filter@example.com")
    active_user = create_user("active-filter@example.com")
    expired_user = create_user("expired-filter@example.com")
    Member.objects.create(
        user=active_user,
        membership_type=membership_type,
        status=MembershipStatus.ACTIVE,
        expiry_date=timezone.localdate() + timedelta(days=365),
    )
    Member.objects.create(
        user=expired_user,
        membership_type=membership_type,
        status=MembershipStatus.EXPIRED,
        expiry_date=timezone.localdate() - timedelta(days=1),
    )

    api_client.force_authenticate(committee)
    response = api_client.get(
        reverse("member-list", kwargs={"version": "v1"}),
        {"status": MembershipStatus.ACTIVE},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["results"][0]["status"] == MembershipStatus.ACTIVE


@pytest.mark.django_db
def test_application_api_uses_service_layer(api_client, membership_type):
    applicant = create_user("application-api@example.com")

    api_client.force_authenticate(applicant)
    response = api_client.post(
        reverse("membership-application-list", kwargs={"version": "v1"}),
        {
            "membership_type": str(membership_type.id),
            "professional_background": "Conservation field work",
        },
        format="json",
    )

    assert response.status_code == 201
    application = MembershipApplication.objects.get(applicant=applicant)
    assert application.professional_background == "Conservation field work"
    assert application.approval_requests.exists()
