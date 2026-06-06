from __future__ import annotations

import factory
from django.utils import timezone

from apps.certificates.models import (
    Certificate,
    CertificateStatus,
    CertificateVerificationLog,
    VerificationResult,
)

from .accounts_factories import CommitteeUserFactory, UserFactory


class CertificateFactory(factory.django.DjangoModelFactory):
    """QR-verifiable certificate factory."""

    class Meta:
        model = Certificate

    certificate_code = factory.Sequence(lambda n: f"CERT-2026-{n:04d}")
    user = factory.SubFactory(UserFactory)
    full_name = factory.LazyAttribute(lambda obj: obj.user.get_full_name())
    certificate_title = "Environmental Membership Certificate"
    issued_for = "Association membership standing."
    issued_date = factory.LazyFunction(timezone.now)
    status = CertificateStatus.ACTIVE
    qr_token = factory.Sequence(lambda n: f"test-token-{n}")
    issued_by = factory.SubFactory(CommitteeUserFactory)


class VerificationLogFactory(factory.django.DjangoModelFactory):
    """Certificate verification audit-log factory."""

    class Meta:
        model = CertificateVerificationLog

    certificate = factory.SubFactory(CertificateFactory)
    accessed_at = factory.LazyFunction(timezone.now)
    ip_address = "127.0.0.1"
    user_agent = "pytest"
    verification_result = VerificationResult.VALID
