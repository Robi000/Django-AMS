from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CommitteeProfile, User
from apps.approvals.models import ApprovalRule, ApprovalVote
from apps.core.choices import MembershipStatus
from apps.members.models import Member, MembershipApplication, MembershipType


@pytest.fixture()
def api_client():
    return APIClient()


@pytest.fixture()
def membership_type():
    return MembershipType.objects.create(
        name="Regular",
        fee_amount=Decimal("100.00"),
        validity_period_months=12,
    )


def create_user(email: str) -> User:
    return User.objects.create_user(email=email, password="StrongerPass123!")


def make_committee_user(
    email: str,
    position: str = CommitteeProfile.Position.SECRETARY,
) -> User:
    user = create_user(email)
    CommitteeProfile.objects.create(
        user=user,
        position=position,
    )
    user.refresh_from_db()
    return user


def make_super_admin(email: str) -> User:
    return User.objects.create_superuser(
        email=email,
        password="StrongerPass123!",
    )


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
    approval_request = application.approval_requests.first()
    assert response.json()["approval_request_id"] == str(approval_request.id)


@pytest.mark.django_db
def test_duplicate_open_application_is_rejected(api_client, membership_type):
    applicant = create_user("duplicate-application@example.com")
    MembershipApplication.objects.create(
        applicant=applicant,
        membership_type=membership_type,
        professional_background="Existing application.",
    )

    api_client.force_authenticate(applicant)
    response = api_client.post(
        reverse("membership-application-list", kwargs={"version": "v1"}),
        {
            "membership_type": str(membership_type.id),
            "professional_background": "Second application.",
        },
        format="json",
    )

    assert response.status_code == 400
    assert "in progress" in str(response.json()).lower()


@pytest.mark.django_db
def test_rejected_application_blocks_reapply_for_15_days(
    api_client,
    membership_type,
):
    applicant = create_user("rejected-window@example.com")
    MembershipApplication.objects.create(
        applicant=applicant,
        membership_type=membership_type,
        status=MembershipStatus.REJECTED,
        professional_background="Recently rejected.",
    )

    api_client.force_authenticate(applicant)
    response = api_client.post(
        reverse("membership-application-list", kwargs={"version": "v1"}),
        {
            "membership_type": str(membership_type.id),
            "professional_background": "Trying too soon.",
        },
        format="json",
    )

    assert response.status_code == 400
    assert "reapply after" in str(response.json()).lower()


@pytest.mark.django_db
def test_rejected_application_allows_reapply_after_15_days(
    api_client,
    membership_type,
):
    applicant = create_user("rejected-ready@example.com")
    rejected_application = MembershipApplication.objects.create(
        applicant=applicant,
        membership_type=membership_type,
        status=MembershipStatus.REJECTED,
        professional_background="Old rejected application.",
    )
    MembershipApplication.objects.filter(pk=rejected_application.pk).update(
        updated_at=timezone.now() - timedelta(days=16),
    )

    api_client.force_authenticate(applicant)
    response = api_client.post(
        reverse("membership-application-list", kwargs={"version": "v1"}),
        {
            "membership_type": str(membership_type.id),
            "professional_background": "Ready to reapply.",
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.json()["approval_request_id"]
    assert MembershipApplication.objects.filter(applicant=applicant).count() == 2


@pytest.mark.django_db
def test_applicant_can_see_approval_vote_status_and_comments(
    api_client,
    membership_type,
):
    applicant = create_user("vote-comments-applicant@example.com")
    application = MembershipApplication.objects.create(
        applicant=applicant,
        membership_type=membership_type,
        professional_background="Needs committee review.",
    )
    committee = make_committee_user("vote-comments-secretary@example.com")
    from apps.members import services

    approval_request = services.ensure_application_approval_request(application)
    ApprovalVote.objects.create(
        approval_request=approval_request,
        voter=committee,
        decision=ApprovalVote.Decision.REJECT,
        committee_position=CommitteeProfile.Position.SECRETARY,
        comments="Please provide stronger supporting documents.",
    )

    api_client.force_authenticate(applicant)
    response = api_client.get(
        reverse(
            "membership-application-detail",
            kwargs={"version": "v1", "pk": application.id},
        )
    )

    payload = response.json()

    assert response.status_code == 200
    assert payload["approval_status"] == "pending"
    assert payload["approval_vote_counts"]["reject"] == 1
    assert payload["approval_votes"][0]["comments"] == (
        "Please provide stronger supporting documents."
    )


@pytest.mark.django_db
def test_committee_application_detail_backfills_missing_approval_request(
    api_client,
    membership_type,
):
    applicant = create_user("legacy-application@example.com")
    committee = make_committee_user("application-backfill@example.com")
    application = MembershipApplication.objects.create(
        applicant=applicant,
        membership_type=membership_type,
        professional_background="Created before approval hook existed.",
    )

    api_client.force_authenticate(committee)
    response = api_client.get(
        reverse(
            "membership-application-detail",
            kwargs={"version": "v1", "pk": application.id},
        )
    )

    application.refresh_from_db()
    approval_request = application.approval_requests.get()

    assert response.status_code == 200
    assert response.json()["approval_request_id"] == str(approval_request.id)
    assert approval_request.action_type == (
        ApprovalRule.ActionType.MEMBERSHIP_APPLICATION
    )


@pytest.mark.django_db
def test_committee_can_create_dynamic_membership_type(api_client):
    committee = make_committee_user("membership-type-admin@example.com")

    api_client.force_authenticate(committee)
    response = api_client.post(
        reverse("membership-type-list", kwargs={"version": "v1"}),
        {
            "name": "Corporate Membership",
            "description": "Organization-level membership.",
            "fee_amount": "10000.00",
            "validity_period_months": 12,
            "requires_payment": True,
            "is_active": True,
            "display_order": 5,
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Corporate Membership"
    assert response.json()["display_order"] == 5
    assert MembershipType.objects.filter(name="Corporate Membership").exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "position",
    [
        CommitteeProfile.Position.PRESIDENT,
        CommitteeProfile.Position.DEPUTY_PRESIDENT,
        CommitteeProfile.Position.SECRETARY,
        CommitteeProfile.Position.FINANCE,
        CommitteeProfile.Position.ACCOUNTANT,
    ],
)
def test_membership_type_governance_positions_can_write(
    api_client,
    position,
):
    committee = make_committee_user(
        f"type-{position}@example.com",
        position=position,
    )

    api_client.force_authenticate(committee)
    response = api_client.post(
        reverse("membership-type-list", kwargs={"version": "v1"}),
        {
            "name": f"{position.title()} Type",
            "fee_amount": "50.00",
            "validity_period_months": 12,
            "requires_payment": True,
        },
        format="json",
    )

    assert response.status_code == 201


@pytest.mark.django_db
def test_super_admin_can_write_membership_type(api_client):
    super_admin = make_super_admin("type-super-admin@example.com")

    api_client.force_authenticate(super_admin)
    response = api_client.post(
        reverse("membership-type-list", kwargs={"version": "v1"}),
        {
            "name": "International",
            "fee_amount": "500.00",
            "validity_period_months": 12,
            "requires_payment": True,
        },
        format="json",
    )

    assert response.status_code == 201


@pytest.mark.django_db
def test_free_membership_type_forces_zero_fee(api_client):
    committee = make_committee_user("free-type-admin@example.com")

    api_client.force_authenticate(committee)
    response = api_client.post(
        reverse("membership-type-list", kwargs={"version": "v1"}),
        {
            "name": "Volunteer",
            "fee_amount": "250.00",
            "validity_period_months": 6,
            "requires_payment": False,
            "is_active": True,
        },
        format="json",
    )

    assert response.status_code == 201
    assert Decimal(response.json()["fee_amount"]) == Decimal("0.00")


@pytest.mark.django_db
def test_regular_member_cannot_create_membership_type(api_client):
    user = create_user("member-type-denied@example.com")

    api_client.force_authenticate(user)
    response = api_client.post(
        reverse("membership-type-list", kwargs={"version": "v1"}),
        {
            "name": "Denied Type",
            "fee_amount": "10.00",
            "validity_period_months": 12,
            "requires_payment": True,
        },
        format="json",
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_regular_user_can_read_active_membership_types_only(api_client):
    user = create_user("type-reader@example.com")
    active_type = MembershipType.objects.create(
        name="Associate",
        fee_amount=Decimal("75.00"),
        validity_period_months=12,
        display_order=2,
    )
    inactive_type = MembershipType.objects.create(
        name="Inactive Hidden",
        fee_amount=Decimal("75.00"),
        validity_period_months=12,
        is_active=False,
        display_order=1,
    )

    api_client.force_authenticate(user)
    response = api_client.get(
        reverse("membership-type-list", kwargs={"version": "v1"})
    )

    assert response.status_code == 200
    names = {item["name"] for item in response.json()["results"]}
    assert active_type.name in names
    assert inactive_type.name not in names


@pytest.mark.django_db
def test_membership_type_search_filter_ordering_and_pagination(api_client):
    committee = make_committee_user("type-list-admin@example.com")
    MembershipType.objects.create(
        name="Corporate",
        description="Organization-level paid membership.",
        fee_amount=Decimal("15000.00"),
        validity_period_months=12,
        requires_payment=True,
        display_order=20,
    )
    MembershipType.objects.create(
        name="Volunteer",
        description="Free service membership.",
        fee_amount=Decimal("0.00"),
        validity_period_months=6,
        requires_payment=False,
        display_order=10,
    )
    MembershipType.objects.create(
        name="Inactive Corporate",
        description="Inactive paid membership.",
        fee_amount=Decimal("1000.00"),
        validity_period_months=12,
        requires_payment=True,
        is_active=False,
        display_order=30,
    )

    api_client.force_authenticate(committee)
    list_url = reverse("membership-type-list", kwargs={"version": "v1"})
    response = api_client.get(
        list_url,
        {
            "is_active": True,
            "requires_payment": False,
            "ordering": "display_order",
            "page_size": 1,
        },
    )

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["results"][0]["name"] == "Volunteer"

    search_response = api_client.get(list_url, {"search": "Corporate"})

    assert search_response.status_code == 200
    assert search_response.json()["count"] == 2
    assert [
        item["name"] for item in search_response.json()["results"]
    ] == ["Corporate", "Inactive Corporate"]


@pytest.mark.django_db
def test_inactive_membership_type_cannot_be_used_for_application(api_client):
    applicant = create_user("inactive-type-applicant@example.com")
    inactive_type = MembershipType.objects.create(
        name="Inactive Type",
        fee_amount=Decimal("50.00"),
        validity_period_months=12,
        is_active=False,
    )

    api_client.force_authenticate(applicant)
    response = api_client.post(
        reverse("membership-application-list", kwargs={"version": "v1"}),
        {
            "membership_type": str(inactive_type.id),
            "professional_background": "Testing inactive type.",
        },
        format="json",
    )

    assert response.status_code == 400


@pytest.mark.django_db
def test_membership_type_delete_soft_deactivates_and_patch_restores(api_client):
    committee = make_committee_user("type-delete-admin@example.com")
    membership_type = MembershipType.objects.create(
        name="Temporary Member",
        fee_amount=Decimal("20.00"),
        validity_period_months=3,
    )

    api_client.force_authenticate(committee)
    detail_url = reverse(
        "membership-type-detail",
        kwargs={"version": "v1", "pk": membership_type.id},
    )
    delete_response = api_client.delete(detail_url)

    membership_type = MembershipType.all_objects.get(pk=membership_type.id)
    assert delete_response.status_code == 204
    assert membership_type.is_deleted is True
    assert membership_type.is_active is False

    patch_response = api_client.patch(
        detail_url,
        {"is_active": True},
        format="json",
    )
    membership_type = MembershipType.all_objects.get(pk=membership_type.id)

    assert patch_response.status_code == 200
    assert membership_type.is_deleted is False
    assert membership_type.is_active is True
