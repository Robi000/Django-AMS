from __future__ import annotations

from config.celery import app

from .services.analytics_service import AnalyticsService
from .services.dashboard_service import DashboardService
from .services.summary_service import SummaryService


@app.task(name="reports.refresh_dashboard_cache")
def refresh_dashboard_cache() -> dict[str, bool]:
    """Refresh dashboard cache entries for governance dashboards."""
    AnalyticsService.invalidate_prefix("reports:dashboard:")
    DashboardService.executive_dashboard()
    DashboardService.finance_dashboard()
    DashboardService.membership_dashboard()
    DashboardService.approval_dashboard()
    return {
        "executive": True,
        "finance": True,
        "membership": True,
        "approvals": True,
    }


@app.task(name="reports.generate_scheduled_report_placeholder")
def generate_scheduled_report_placeholder() -> dict[str, bool]:
    """Idempotent placeholder for future scheduled report delivery."""
    SummaryService.governance_summary()
    return {"generated": True}


@app.task(name="reports.generate_recurring_export_placeholder")
def generate_recurring_export_placeholder(export_type: str) -> dict[str, str]:
    """Safe retryable placeholder for recurring CSV export delivery."""
    return {"export_type": export_type, "status": "ready"}


@app.task(name="reports.monthly_analytics_snapshot_placeholder")
def monthly_analytics_snapshot_placeholder() -> dict[str, bool]:
    """Placeholder for future immutable analytics snapshots."""
    SummaryService.governance_summary()
    return {"snapshot_ready": True}
