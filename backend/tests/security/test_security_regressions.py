from __future__ import annotations

from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError

from apps.approvals.models import ApprovalVote
from apps.approvals.services import vote_submission_service
from apps.documents.models import DocumentVisibilityLevel
from apps.documents.services import AccessService, DocumentAccessAction
from apps.finance.services import ExpenseService
from tests.factories.documents_factories import DocumentFactory

pytestmark = [pytest.mark.django_db, pytest.mark.security]


def test_approval_tampering_duplicate_vote_blocked(
    approval_request, president_user
):
    vote_submission_service(
        approval_request=approval_request,
        voter=president_user,
        decision=ApprovalVote.Decision.APPROVE,
    )

    with pytest.raises(ValidationError):
        vote_submission_service(
            approval_request=approval_request,
            voter=president_user,
            decision=ApprovalVote.Decision.REJECT,
        )


def test_restricted_file_access_requires_access_service(user):
    document = DocumentFactory()
    document.access_rule.visibility_level = (
        DocumentVisibilityLevel.COMMITTEE_ONLY
    )
    document.access_rule.save()

    with pytest.raises(PermissionDenied):
        AccessService.enforce(
            user=user,
            document=document,
            action=DocumentAccessAction.DOWNLOAD,
        )


def test_non_finance_user_cannot_submit_expense(
    user, expense_category, bank_account
):
    with pytest.raises(PermissionDenied):
        ExpenseService.create_expense(
            actor=user,
            receiver_name="Escalation Supplier",
            amount=Decimal("10.00"),
            category=expense_category,
            bank_from=bank_account,
            reason="Privilege escalation attempt.",
        )


def test_inactive_user_cannot_hold_active_committee_profile(inactive_user):
    from apps.accounts.models import CommitteeProfile

    profile = CommitteeProfile(
        user=inactive_user,
        position=CommitteeProfile.Position.SECRETARY,
        is_active=True,
    )

    with pytest.raises(ValidationError):
        profile.full_clean()
