from __future__ import annotations

import pytest

from apps.finance.tasks import monthly_auto_closing_reminder
from apps.reports.tasks import refresh_dashboard_cache

pytestmark = pytest.mark.django_db


def test_celery_tasks_run_in_eager_test_mode():
    report_result = refresh_dashboard_cache()
    finance_result = monthly_auto_closing_reminder()

    assert report_result["executive"] is True
    assert "pending_count" in finance_result
