from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core.choices import MembershipStatus
from apps.core.utils.identifiers import generate_member_number

from .models import (
    Member,
    MemberDocument,
    MembershipApplication,
    MembershipRenewal,
    MembershipStatusHistory,
    MembershipType,
    PaymentStatus,
    RenewalStatus,
)


@dataclass(frozen=True)
class HookResult:
    """Represents a placeholder integration hook result."""

    triggered: bool
    name: str
    payload: dict[str, Any]


def create_approval_request(application: MembershipApplication) -> HookResult:
    """Create a generic approval request for a membership application."""
    from apps.approvals.models import ApprovalRule
    from apps.approvals.services import (
        create_approval_request as create_request,
    )

    approval_request = create_request(
        target=application,
        requested_by=application.applicant,
        action_type=ApprovalRule.ActionType.MEMBERSHIP_APPLICATION,
    )
    return HookResult(
        triggered=True,
        name="approval_request",
        payload={
            "application_id": str(application.id),
            "approval_request_id": str(approval_request.id),
        },
    )


def send_notification(user, event: str, payload: dict[str, Any]) -> HookResult:
    """Placeholder for future notifications app integration."""
    return HookResult(
        triggered=True,
        name=event,
        payload={"user_id": str(user.id), **payload},
    )


def _add_months(value: date, months: int) -> date:
    """Add calendar months without external dependencies."""
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    month_lengths = [31, 29 if year % 4 == 0 else 28, 31, 30, 31, 30]
    month_lengths += [31, 31, 30, 31, 30, 31]
    return value.replace(
        day=min(value.day, month_lengths[month - 1]), month=month, year=year
    )


def _payment_status_for_type(membership_type: MembershipType) -> str:
    if membership_type.name == MembershipType.Type.HONORARY:
        return PaymentStatus.NOT_REQUIRED
    if membership_type.fee_amount == Decimal("0.00"):
        return PaymentStatus.NOT_REQUIRED
    return PaymentStatus.PENDING


def _next_member_number() -> str:
    sequence = Member.all_objects.count() + 1
    return generate_member_number(sequence=sequence)


def _create_status_history(
    *,
    member: Member,
    previous_status: str,
    new_status: str,
    changed_by=None,
    reason: str = "",
) -> MembershipStatusHistory:
    return MembershipStatusHistory.objects.create(
        member=member,
        previous_status=previous_status,
        new_status=new_status,
        changed_by=changed_by,
        reason=reason,
    )


@transaction.atomic
def submit_membership_application(
    *,
    applicant,
    membership_type: MembershipType,
    professional_background: str = "",
    documents: list[dict[str, Any]] | None = None,
    created_by=None,
) -> MembershipApplication:
    """Create a submitted application and trigger approval placeholder."""
    if not membership_type.is_active:
        raise ValidationError("Membership type is not active.")

    application = MembershipApplication.objects.create(
        applicant=applicant,
        membership_type=membership_type,
        professional_background=professional_background,
        created_by=created_by,
        updated_by=created_by,
    )

    for document in documents or []:
        MemberDocument.objects.create(
            application=application,
            document_type=document["document_type"],
            file=document["file"],
            created_by=created_by,
            updated_by=created_by,
        )

    create_approval_request(application)
    send_notification(
        applicant,
        "membership_application_submitted",
        {"application_id": str(application.id)},
    )
    return application


@transaction.atomic
def activate_member_from_application(
    *,
    application: MembershipApplication,
    activated_by=None,
) -> Member:
    """Convert an approved application into an active member."""
    if application.status != MembershipStatus.APPROVED:
        raise ValidationError("Only approved applications can be activated.")

    join_date = timezone.localdate()
    expiry_date = _add_months(
        join_date,
        application.membership_type.validity_period_months,
    )

    try:
        member = Member.objects.create(
            user=application.applicant,
            member_number=_next_member_number(),
            membership_type=application.membership_type,
            join_date=join_date,
            status=MembershipStatus.ACTIVE,
            expiry_date=expiry_date,
            payment_status=_payment_status_for_type(
                application.membership_type
            ),
            created_by=activated_by,
            updated_by=activated_by,
        )
    except IntegrityError as exc:
        raise ValidationError("User already has a membership.") from exc

    MemberDocument.objects.filter(
        application=application, member__isnull=True
    ).update(member=member)
    previous_status = application.status
    application.status = MembershipStatus.ACTIVE
    application.updated_by = activated_by
    application.save(update_fields=["status", "updated_by", "updated_at"])
    _create_status_history(
        member=member,
        previous_status=previous_status,
        new_status=MembershipStatus.ACTIVE,
        changed_by=activated_by,
        reason="Membership activated from approved application.",
    )
    return member


@transaction.atomic
def suspend_member(*, member: Member, reason: str, changed_by=None) -> Member:
    """Suspend a member and write a status history record."""
    previous_status = member.status
    member.status = MembershipStatus.SUSPENDED
    member.updated_by = changed_by
    member.save(update_fields=["status", "updated_by", "updated_at"])
    _create_status_history(
        member=member,
        previous_status=previous_status,
        new_status=MembershipStatus.SUSPENDED,
        changed_by=changed_by,
        reason=reason,
    )
    return member


@transaction.atomic
def process_expired_members(reference_date: date | None = None) -> int:
    """Expire active members whose expiry date has passed."""
    today = reference_date or timezone.localdate()
    expired_members = list(
        Member.objects.filter(
            status=MembershipStatus.ACTIVE,
            expiry_date__lt=today,
        )
    )

    for member in expired_members:
        previous_status = member.status
        member.status = MembershipStatus.EXPIRED
        member.save(update_fields=["status", "updated_at"])
        _create_status_history(
            member=member,
            previous_status=previous_status,
            new_status=MembershipStatus.EXPIRED,
            reason="Membership expired by scheduled processing.",
        )

    return len(expired_members)


@transaction.atomic
def renew_membership(
    *,
    member: Member,
    months: int | None = None,
    amount_due: Decimal | None = None,
    payment_status: str = PaymentStatus.PAID,
    changed_by=None,
) -> MembershipRenewal:
    """Create a renewal record and extend membership expiry."""
    renewal_months = months or member.membership_type.validity_period_months
    period_start = max(member.expiry_date, timezone.localdate())
    period_end = _add_months(period_start, renewal_months)
    amount = amount_due
    if amount is None:
        amount = member.membership_type.fee_amount

    renewal = MembershipRenewal.objects.create(
        member=member,
        renewal_period=f"{period_start:%Y%m%d}-{period_end:%Y%m%d}",
        period_start=period_start,
        period_end=period_end,
        amount_due=amount,
        payment_status=payment_status,
        renewal_status=RenewalStatus.COMPLETED,
        created_by=changed_by,
        updated_by=changed_by,
    )

    previous_status = member.status
    member.expiry_date = period_end
    member.status = MembershipStatus.ACTIVE
    member.payment_status = payment_status
    member.updated_by = changed_by
    member.save(
        update_fields=[
            "expiry_date",
            "status",
            "payment_status",
            "updated_by",
            "updated_at",
        ]
    )

    _create_status_history(
        member=member,
        previous_status=previous_status,
        new_status=MembershipStatus.ACTIVE,
        changed_by=changed_by,
        reason="Membership renewed.",
    )
    return renewal
