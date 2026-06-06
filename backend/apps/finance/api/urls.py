from __future__ import annotations

from django.urls import path
from rest_framework.routers import SimpleRouter

from .export_views import FinanceCSVExportAPIView
from .reporting_views import MonthlyClosingAPIView, ReconciliationAPIView
from .summary_views import MonthlySummaryAPIView
from .views import (
    BalanceMovementViewSet,
    BalanceSnapshotViewSet,
    BankAccountViewSet,
    ExpenseTransactionViewSet,
    FinanceAuditLogViewSet,
    FinanceCategoryViewSet,
    FinanceWorkflowViewSet,
    FinancialAttachmentViewSet,
    IncomeTransactionViewSet,
    InterestAdjustmentViewSet,
    ReceiptViewSet,
)

router = SimpleRouter()
router.register(
    "categories", FinanceCategoryViewSet, basename="finance-category"
)
router.register("banks", BankAccountViewSet, basename="finance-bank")
router.register("income", IncomeTransactionViewSet, basename="finance-income")
router.register(
    "expenses", ExpenseTransactionViewSet, basename="finance-expense"
)
router.register(
    "adjustments",
    InterestAdjustmentViewSet,
    basename="finance-adjustment",
)
router.register("receipts", ReceiptViewSet, basename="finance-receipt")
router.register(
    "snapshots", BalanceSnapshotViewSet, basename="finance-snapshot"
)
router.register(
    "movements", BalanceMovementViewSet, basename="finance-movement"
)
router.register("audit", FinanceAuditLogViewSet, basename="finance-audit")
router.register(
    "attachments",
    FinancialAttachmentViewSet,
    basename="finance-attachment",
)
router.register(
    "workflow", FinanceWorkflowViewSet, basename="finance-workflow"
)

urlpatterns = [
    path(
        "summary/monthly/",
        MonthlySummaryAPIView.as_view(),
        name="finance-monthly-summary",
    ),
    path(
        "closing/monthly/",
        MonthlyClosingAPIView.as_view(),
        name="finance-monthly-closing",
    ),
    path(
        "reconciliation/",
        ReconciliationAPIView.as_view(),
        name="finance-reconciliation",
    ),
    path(
        "exports/csv/",
        FinanceCSVExportAPIView.as_view(),
        name="finance-csv-export",
    ),
] + router.urls
