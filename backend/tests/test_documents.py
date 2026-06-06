from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CommitteeProfile, User
from apps.approvals.models import ApprovalRequest, ApprovalRule
from apps.approvals.services import resolve_approval
from apps.core.choices import ApprovalStatus, DocumentStatus, MembershipStatus
from apps.documents.models import (
    Document,
    DocumentAccessLog,
    DocumentApprovalRecord,
    DocumentAuditLog,
    DocumentCategory,
    DocumentDepartmentTag,
    DocumentVersion,
    DocumentVisibilityLevel,
)
from apps.documents.services import DocumentService
from apps.members.models import Member, MembershipType


@pytest.fixture()
def membership_type():
    return MembershipType.objects.create(
        name=MembershipType.Type.REGULAR,
        fee_amount=Decimal("100.00"),
        validity_period_months=12,
    )


@pytest.fixture()
def category():
    return DocumentCategory.objects.create(
        name="Policy",
        description="Governance policy documents",
    )


@pytest.fixture()
def department_tag():
    return DocumentDepartmentTag.objects.create(name="Governance")


def make_file(name: str = "policy.pdf", content: bytes = b"PDF data"):
    return SimpleUploadedFile(
        name,
        content,
        content_type="application/pdf",
    )


def make_user(email: str) -> User:
    return User.objects.create_user(email=email, password="StrongerPass123!")


def make_committee_user(email: str, position: str = "secretary") -> User:
    user = make_user(email)
    CommitteeProfile.objects.create(user=user, position=position)
    user.refresh_from_db()
    return user


def make_member(
    email: str,
    membership_type: MembershipType,
    status: str = MembershipStatus.ACTIVE,
) -> tuple[User, Member]:
    user = make_user(email)
    member = Member.objects.create(
        user=user,
        membership_type=membership_type,
        expiry_date=timezone.localdate() + timedelta(days=365),
        status=status,
    )
    return user, member


def create_document(
    actor: User,
    category: DocumentCategory,
    department_tag: DocumentDepartmentTag,
    *,
    requires_approval: bool = True,
    visibility_level: str = DocumentVisibilityLevel.COMMITTEE_ONLY,
) -> Document:
    return DocumentService.create_document(
        actor=actor,
        title="Environmental Governance Policy",
        description="Controlled policy document.",
        category=category,
        department_tags=[department_tag],
        uploaded_file=make_file(),
        change_summary="Initial version",
        requires_approval=requires_approval,
        visibility_level=visibility_level,
        allow_download=True,
        allow_version_history=True,
    )


@pytest.mark.django_db
def test_document_creation_creates_version_access_rule_and_approval(
    category,
    department_tag,
):
    committee = make_committee_user("document-create@example.com")

    document = create_document(committee, category, department_tag)

    assert document.document_number.startswith(
        f"DOC-{timezone.localdate().year}-"
    )
    assert document.status == DocumentStatus.REVIEW
    assert document.current_version.version_number == 1
    assert document.versions.count() == 1
    assert document.access_rule.visibility_level == (
        DocumentVisibilityLevel.COMMITTEE_ONLY
    )
    assert ApprovalRequest.objects.filter(
        object_id=str(document.id),
        action_type=ApprovalRule.ActionType.DOCUMENT_APPROVAL,
    ).exists()
    assert DocumentApprovalRecord.objects.filter(document=document).exists()
    assert DocumentAuditLog.objects.filter(
        document=document,
        action=DocumentAuditLog.Action.CREATED,
    ).exists()
    assert DocumentAuditLog.objects.filter(
        document=document,
        action=DocumentAuditLog.Action.APPROVAL_REQUESTED,
    ).exists()


@pytest.mark.django_db
def test_upload_new_version_preserves_history(category, department_tag):
    committee = make_committee_user("document-version@example.com")
    document = create_document(
        committee,
        category,
        department_tag,
        requires_approval=False,
    )
    first_version = document.current_version

    second_version = DocumentService.upload_new_version(
        document=document,
        actor=committee,
        uploaded_file=make_file("policy-v2.pdf", b"PDF data v2"),
        change_summary="Updated governance rules.",
    )
    document.refresh_from_db()
    first_version.refresh_from_db()

    assert first_version.is_active_version is False
    assert second_version.is_active_version is True
    assert second_version.version_number == 2
    assert document.current_version == second_version
    assert document.versions.count() == 2
    assert first_version.file_name == "policy.pdf"
    assert second_version.file_name == "policy-v2.pdf"
    assert first_version.file_hash != second_version.file_hash


@pytest.mark.django_db
def test_document_version_file_metadata_is_immutable(category, department_tag):
    committee = make_committee_user("document-immutable@example.com")
    document = create_document(committee, category, department_tag)
    version = document.current_version

    version.file_name = "changed.pdf"

    with pytest.raises(ValidationError):
        version.save()

    with pytest.raises(ValidationError):
        version.delete()


@pytest.mark.django_db
def test_soft_delete_hides_document_but_preserves_versions(
    category,
    department_tag,
):
    committee = make_committee_user("document-delete@example.com")
    document = create_document(committee, category, department_tag)
    version_id = document.current_version_id

    DocumentService.soft_delete_document(document=document, actor=committee)

    document.refresh_from_db()
    assert document.is_deleted is True
    assert not Document.objects.filter(pk=document.pk).exists()
    assert DocumentVersion.objects.filter(pk=version_id).exists()
    assert document.versions.count() == 1

    with pytest.raises(ValidationError):
        document.hard_delete()


@pytest.mark.django_db
def test_access_rules_enforce_committee_and_member_visibility(
    category,
    department_tag,
    membership_type,
):
    committee = make_committee_user("document-access@example.com")
    member_user, _member = make_member(
        "document-member@example.com",
        membership_type,
    )
    non_member = make_user("document-non-member@example.com")
    committee_only = create_document(
        committee,
        category,
        department_tag,
        visibility_level=DocumentVisibilityLevel.COMMITTEE_ONLY,
    )
    members_only = create_document(
        committee,
        category,
        department_tag,
        requires_approval=False,
        visibility_level=DocumentVisibilityLevel.MEMBERS_ONLY,
    )

    assert DocumentService.can_user_access_document(
        committee,
        committee_only,
    )
    assert not DocumentService.can_user_access_document(
        member_user,
        committee_only,
    )
    assert DocumentService.can_user_access_document(member_user, members_only)
    assert not DocumentService.can_user_access_document(
        non_member, members_only
    )


@pytest.mark.django_db
def test_download_endpoint_streams_file_and_logs_access(
    category,
    department_tag,
    membership_type,
):
    committee = make_committee_user("document-download@example.com")
    member_user, _member = make_member(
        "document-download-member@example.com",
        membership_type,
    )
    document = create_document(
        committee,
        category,
        department_tag,
        requires_approval=False,
        visibility_level=DocumentVisibilityLevel.MEMBERS_ONLY,
    )
    client = APIClient()
    client.force_authenticate(member_user)

    response = client.get(
        reverse(
            "document-download",
            kwargs={"version": "v1", "pk": str(document.id)},
        ),
        REMOTE_ADDR="127.0.0.5",
        HTTP_USER_AGENT="document-test-agent",
    )

    assert response.status_code == 200
    assert "attachment" in response["Content-Disposition"]
    assert DocumentAuditLog.objects.filter(
        document=document,
        action=DocumentAuditLog.Action.DOWNLOADED,
        actor=member_user,
        ip_address="127.0.0.5",
    ).exists()
    assert DocumentAccessLog.objects.filter(
        document=document,
        action=DocumentAccessLog.Action.DOWNLOAD,
        status=DocumentAccessLog.Status.SUCCESS,
        user=member_user,
    ).exists()
    response.close()


@pytest.mark.django_db
def test_denied_download_attempt_is_audited(category, department_tag):
    committee = make_committee_user("document-denied@example.com")
    outsider = make_user("document-outsider@example.com")
    document = create_document(
        committee,
        category,
        department_tag,
        requires_approval=False,
        visibility_level=DocumentVisibilityLevel.COMMITTEE_ONLY,
    )
    client = APIClient()
    client.force_authenticate(outsider)

    response = client.get(
        reverse(
            "document-download",
            kwargs={"version": "v1", "pk": str(document.id)},
        )
    )

    assert response.status_code == 403
    assert DocumentAuditLog.objects.filter(
        document=document,
        action=DocumentAuditLog.Action.ACCESS_DENIED,
        actor=outsider,
    ).exists()
    assert DocumentAccessLog.objects.filter(
        document=document,
        action=DocumentAccessLog.Action.DOWNLOAD,
        status=DocumentAccessLog.Status.DENIED,
        user=outsider,
    ).exists()


@pytest.mark.django_db
def test_committee_api_create_upload_version_and_update_access(
    category,
    department_tag,
    membership_type,
):
    committee = make_committee_user("document-api@example.com")
    client = APIClient()
    client.force_authenticate(committee)

    create_response = client.post(
        reverse("document-list", kwargs={"version": "v1"}),
        {
            "title": "API Controlled Document",
            "description": "Created through the API.",
            "category": str(category.id),
            "department_tags": [str(department_tag.id)],
            "file": make_file("api-doc.pdf", b"API document"),
            "change_summary": "Initial API upload.",
            "requires_approval": "false",
            "visibility_level": DocumentVisibilityLevel.COMMITTEE_ONLY,
            "allow_download": "true",
            "allow_version_history": "true",
        },
        format="multipart",
    )
    document_id = create_response.json()["id"]
    version_response = client.post(
        reverse(
            "document-versions",
            kwargs={"version": "v1", "pk": document_id},
        ),
        {
            "file": make_file("api-doc-v2.pdf", b"API document v2"),
            "change_summary": "Second upload.",
        },
        format="multipart",
    )
    access_response = client.patch(
        reverse(
            "document-access",
            kwargs={"version": "v1", "pk": document_id},
        ),
        {
            "visibility_level": DocumentVisibilityLevel.CUSTOM_RULE,
            "allowed_membership_types": [str(membership_type.id)],
            "allowed_committee_positions": ["secretary"],
            "allow_download": True,
            "allow_version_history": True,
        },
        format="json",
    )

    assert create_response.status_code == 201
    assert version_response.status_code == 201
    assert version_response.json()["version_number"] == 2
    assert access_response.status_code == 200
    assert access_response.json()["visibility_level"] == (
        DocumentVisibilityLevel.CUSTOM_RULE
    )


@pytest.mark.django_db
def test_detail_response_does_not_expose_direct_file_url(
    category,
    department_tag,
):
    committee = make_committee_user("document-no-url@example.com")
    document = create_document(
        committee,
        category,
        department_tag,
        requires_approval=False,
    )
    client = APIClient()
    client.force_authenticate(committee)

    response = client.get(
        reverse("document-detail", kwargs={"version": "v1", "pk": document.id})
    )

    assert response.status_code == 200
    payload = response.json()
    assert "file" not in payload["current_version"]
    assert "url" not in payload["current_version"]
    assert DocumentAccessLog.objects.filter(
        document=document,
        action=DocumentAccessLog.Action.VIEW,
        status=DocumentAccessLog.Status.SUCCESS,
        user=committee,
    ).exists()


@pytest.mark.django_db
def test_member_cannot_see_unapproved_member_visible_document(
    category,
    department_tag,
    membership_type,
):
    committee = make_committee_user("document-review-issuer@example.com")
    member_user, _member = make_member(
        "document-review-member@example.com",
        membership_type,
    )
    document = create_document(
        committee,
        category,
        department_tag,
        requires_approval=True,
        visibility_level=DocumentVisibilityLevel.MEMBERS_ONLY,
    )
    client = APIClient()
    client.force_authenticate(member_user)

    list_response = client.get(
        reverse("document-list", kwargs={"version": "v1"})
    )
    detail_response = client.get(
        reverse("document-detail", kwargs={"version": "v1", "pk": document.id})
    )

    assert list_response.status_code == 200
    assert list_response.json()["count"] == 0
    assert detail_response.status_code == 403
    assert DocumentAccessLog.objects.filter(
        document=document,
        action=DocumentAccessLog.Action.VIEW,
        status=DocumentAccessLog.Status.DENIED,
        user=member_user,
    ).exists()


@pytest.mark.django_db
def test_submit_approval_endpoint_returns_existing_pending_request(
    category,
    department_tag,
):
    committee = make_committee_user("document-submit-api@example.com")
    document = create_document(committee, category, department_tag)
    existing = document.approval_records.first().approval_request
    client = APIClient()
    client.force_authenticate(committee)

    response = client.post(
        reverse(
            "document-submit-approval",
            kwargs={"version": "v1", "pk": document.id},
        ),
        {},
        format="json",
    )

    assert response.status_code == 201
    assert response.json()["approval_request_id"] == str(existing.id)


@pytest.mark.django_db
def test_approval_outcome_approves_document(category, department_tag):
    committee = make_committee_user("document-approve@example.com")
    document = create_document(committee, category, department_tag)
    approval_request = document.approval_records.first().approval_request

    resolve_approval(
        approval_request=approval_request,
        final_status=ApprovalStatus.APPROVED,
        resolved_by=committee,
        reason="Secretary approved document.",
    )
    document.refresh_from_db()
    record = document.approval_records.first()

    assert document.status == DocumentStatus.APPROVED
    assert record.status == ApprovalStatus.APPROVED
    assert record.approved_by == committee
    assert DocumentAuditLog.objects.filter(
        document=document,
        action=DocumentAuditLog.Action.APPROVED,
        actor=committee,
    ).exists()


@pytest.mark.django_db
def test_approval_outcome_rejects_document_to_draft(category, department_tag):
    committee = make_committee_user("document-reject@example.com")
    document = create_document(committee, category, department_tag)
    approval_request = document.approval_records.first().approval_request

    resolve_approval(
        approval_request=approval_request,
        final_status=ApprovalStatus.REJECTED,
        resolved_by=committee,
        reason="Needs revision.",
    )
    document.refresh_from_db()

    assert document.status == DocumentStatus.DRAFT
    assert document.approval_records.first().status == ApprovalStatus.REJECTED
    assert DocumentAuditLog.objects.filter(
        document=document,
        action=DocumentAuditLog.Action.REJECTED,
        actor=committee,
    ).exists()


@pytest.mark.django_db
def test_new_version_resets_approved_document_to_review(
    category,
    department_tag,
):
    committee = make_committee_user("document-reset@example.com")
    document = create_document(committee, category, department_tag)
    resolve_approval(
        approval_request=document.approval_records.first().approval_request,
        final_status=ApprovalStatus.APPROVED,
        resolved_by=committee,
        reason="Approved.",
    )
    document.refresh_from_db()

    version = DocumentService.upload_new_version(
        document=document,
        actor=committee,
        uploaded_file=make_file("policy-v2.pdf", b"Reset to review"),
        change_summary="Policy update.",
    )
    document.refresh_from_db()

    assert version.version_number == 2
    assert document.status == DocumentStatus.REVIEW
    assert document.approval_records.filter(
        status=ApprovalStatus.PENDING,
        approval_request__status=ApprovalStatus.PENDING,
    ).exists()


@pytest.mark.django_db
def test_member_cannot_create_document_via_service(
    category,
    department_tag,
    membership_type,
):
    member_user, _member = make_member(
        "document-member-create@example.com",
        membership_type,
    )

    with pytest.raises(PermissionDenied):
        create_document(member_user, category, department_tag)


@pytest.mark.django_db
def test_member_cannot_create_document_via_api(category):
    member_user = make_user("document-api-forbidden@example.com")
    client = APIClient()
    client.force_authenticate(member_user)

    response = client.post(
        reverse("document-list", kwargs={"version": "v1"}),
        {
            "title": "Forbidden Document",
            "category": str(category.id),
            "file": make_file("forbidden.pdf", b"Forbidden"),
        },
        format="multipart",
    )

    assert response.status_code == 403
