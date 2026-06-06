from __future__ import annotations

import pytest

from tests.factories.members_factories import (
    HonoraryMemberFactory,
    MemberFactory,
    StudentMemberFactory,
)


@pytest.fixture()
def regular_member():
    """Regular active member."""
    return MemberFactory()


@pytest.fixture()
def honorary_member():
    """Honorary active member with no payment requirement."""
    return HonoraryMemberFactory()


@pytest.fixture()
def student_member():
    """Student active member."""
    return StudentMemberFactory()
