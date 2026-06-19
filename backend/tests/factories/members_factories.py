from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import factory
from django.utils import timezone

from apps.core.choices import MembershipStatus
from apps.members.models import (
    Member,
    MembershipApplication,
    MembershipRenewal,
    MembershipType,
    PaymentStatus,
    RenewalStatus,
)

from .accounts_factories import UserFactory


class MembershipTypeFactory(factory.django.DjangoModelFactory):
    """Valid membership type."""

    class Meta:
        model = MembershipType
        django_get_or_create = ("name",)

    name = "Regular"
    description = "Standard association membership."
    fee_amount = Decimal("100.00")
    validity_period_months = 12
    requires_payment = True
    is_active = True


class HonoraryMembershipTypeFactory(MembershipTypeFactory):
    """Honorary membership type with no fee."""

    name = "Honorary"
    fee_amount = Decimal("0.00")
    requires_payment = False


class StudentMembershipTypeFactory(MembershipTypeFactory):
    """Student membership type."""

    name = "Student"
    fee_amount = Decimal("25.00")


class MembershipApplicationFactory(factory.django.DjangoModelFactory):
    """Submitted membership application."""

    class Meta:
        model = MembershipApplication

    applicant = factory.SubFactory(UserFactory)
    membership_type = factory.SubFactory(MembershipTypeFactory)
    status = MembershipStatus.APPLIED
    professional_background = "Environmental field work."
    submitted_at = factory.LazyFunction(timezone.now)


class MemberFactory(factory.django.DjangoModelFactory):
    """Active association member."""

    class Meta:
        model = Member

    user = factory.SubFactory(UserFactory)
    membership_type = factory.SubFactory(MembershipTypeFactory)
    join_date = factory.LazyFunction(timezone.localdate)
    status = MembershipStatus.ACTIVE
    expiry_date = factory.LazyFunction(
        lambda: timezone.localdate() + timedelta(days=365)
    )
    payment_status = PaymentStatus.PAID


class HonoraryMemberFactory(MemberFactory):
    """Active honorary member."""

    membership_type = factory.SubFactory(HonoraryMembershipTypeFactory)
    payment_status = PaymentStatus.NOT_REQUIRED


class StudentMemberFactory(MemberFactory):
    """Active student member."""

    membership_type = factory.SubFactory(StudentMembershipTypeFactory)


class RenewalFactory(factory.django.DjangoModelFactory):
    """Membership renewal record."""

    class Meta:
        model = MembershipRenewal

    member = factory.SubFactory(MemberFactory)
    renewal_period = "2026"
    period_start = factory.LazyFunction(timezone.localdate)
    period_end = factory.LazyFunction(
        lambda: timezone.localdate() + timedelta(days=365)
    )
    amount_due = Decimal("100.00")
    payment_status = PaymentStatus.PAID
    renewal_status = RenewalStatus.COMPLETED
