from __future__ import annotations

from django.urls import path

from .views import (
    ApprovalAuditLogsView,
    ApprovalHistoryView,
    PendingApprovalsView,
    VoteView,
)

urlpatterns = [
    path("pending/", PendingApprovalsView.as_view(), name="approvals-pending"),
    path("vote/", VoteView.as_view(), name="approvals-vote"),
    path("history/", ApprovalHistoryView.as_view(), name="approvals-history"),
    path("audit/", ApprovalAuditLogsView.as_view(), name="approvals-audit"),
]
