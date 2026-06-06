from __future__ import annotations

import pytest

from apps.reports.services import MembershipReportingService
from tests.factories.members_factories import MemberFactory

pytestmark = [pytest.mark.django_db, pytest.mark.performance]


def test_membership_totals_use_fixed_query_count(django_assert_num_queries):
    MemberFactory()
    MemberFactory()

    with django_assert_num_queries(5):
        totals = MembershipReportingService.get_member_totals()

    assert totals["total_members"] == 2
