from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from typing import Iterable

from django.core.exceptions import PermissionDenied
from django.utils import timezone

from apps.approvals.models import ApprovalRequest
from apps.certificates.models import Certificate
from apps.finance.models import (
    ExpenseStatus,
    ExpenseTransaction,
    IncomeStatus,
    IncomeTransaction,
)
from apps.members.models import Member
from apps.publications.models import Publication

from ..permissions import (
    has_committee_report_access,
    has_finance_report_access,
)


@dataclass(frozen=True)
class ExportPayload:
    """Streaming CSV payload plus response metadata."""

    filename: str
    headers: list[str]
    rows: Iterable[list]
    metadata: dict


class Echo:
    """CSV pseudo-buffer for streaming responses."""

    def write(self, value):
        return value


class ExportService:
    """Permission-aware CSV export orchestration."""

    EXPORT_TYPES = {
        "membership",
        "finance",
        "publication",
        "certificate",
        "approval",
    }

    @staticmethod
    def build_export(
        *,
        export_type: str,
        actor,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> ExportPayload:
        ExportService._validate_export_permission(export_type, actor)
        if export_type == "membership":
            return ExportService._membership_export(
                actor, start_date, end_date
            )
        if export_type == "finance":
            return ExportService._finance_export(actor, start_date, end_date)
        if export_type == "publication":
            return ExportService._publication_export(
                actor,
                start_date,
                end_date,
            )
        if export_type == "certificate":
            return ExportService._certificate_export(
                actor,
                start_date,
                end_date,
            )
        if export_type == "approval":
            return ExportService._approval_export(actor, start_date, end_date)
        raise ValueError(f"Unsupported export type: {export_type}")

    @staticmethod
    def stream_csv(payload: ExportPayload):
        writer = csv.writer(Echo())
        yield writer.writerow(payload.headers)
        for row in payload.rows:
            yield writer.writerow(row)

    @staticmethod
    def _validate_export_permission(export_type: str, actor) -> None:
        if export_type == "finance":
            allowed = has_finance_report_access(actor)
        else:
            allowed = has_committee_report_access(actor)
        if not allowed:
            raise PermissionDenied(
                "You are not allowed to export this report."
            )

    @staticmethod
    def _metadata(actor, export_type: str, filters: dict) -> dict:
        return {
            "export_type": export_type,
            "generated_by": getattr(actor, "email", ""),
            "generated_at": timezone.now().isoformat(),
            "filters": filters,
        }

    @staticmethod
    def _membership_export(actor, start_date, end_date) -> ExportPayload:
        queryset = Member.objects.select_related("user", "membership_type")
        if start_date:
            queryset = queryset.filter(join_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(join_date__lte=end_date)
        rows = (
            [
                member.member_number,
                member.user.email,
                member.membership_type.name,
                member.status,
                member.join_date,
                member.expiry_date,
            ]
            for member in queryset.order_by("member_number")
        )
        return ExportPayload(
            filename="membership-report.csv",
            headers=[
                "member_number",
                "email",
                "membership_type",
                "status",
                "join_date",
                "expiry_date",
            ],
            rows=rows,
            metadata=ExportService._metadata(
                actor,
                "membership",
                {"start_date": start_date, "end_date": end_date},
            ),
        )

    @staticmethod
    def _finance_export(actor, start_date, end_date) -> ExportPayload:
        income = IncomeTransaction.objects.select_related(
            "category",
            "bank_account",
        ).filter(status=IncomeStatus.FINALIZED)
        expenses = ExpenseTransaction.objects.select_related(
            "category",
            "bank_from",
        ).filter(status=ExpenseStatus.FINALIZED)
        if start_date:
            income = income.filter(finalized_at__date__gte=start_date)
            expenses = expenses.filter(finalized_at__date__gte=start_date)
        if end_date:
            income = income.filter(finalized_at__date__lte=end_date)
            expenses = expenses.filter(finalized_at__date__lte=end_date)

        def rows():
            for item in income.order_by("finalized_at"):
                yield [
                    "income",
                    item.transaction_code,
                    item.payer_name,
                    item.category.name,
                    item.amount,
                    item.bank_account.bank_name,
                    item.finalized_at,
                ]
            for item in expenses.order_by("finalized_at"):
                yield [
                    "expense",
                    item.transaction_code,
                    item.receiver_name,
                    item.category.name,
                    item.amount,
                    item.bank_from.bank_name,
                    item.finalized_at,
                ]

        return ExportPayload(
            filename="finance-report.csv",
            headers=[
                "transaction_type",
                "transaction_code",
                "party",
                "category",
                "amount",
                "bank",
                "finalized_at",
            ],
            rows=rows(),
            metadata=ExportService._metadata(
                actor,
                "finance",
                {"start_date": start_date, "end_date": end_date},
            ),
        )

    @staticmethod
    def _publication_export(actor, start_date, end_date) -> ExportPayload:
        queryset = Publication.objects.select_related("category")
        if start_date:
            queryset = queryset.filter(created_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__date__lte=end_date)
        rows = (
            [
                item.title,
                item.status,
                item.approval_status,
                item.category.name if item.category else "",
                item.author_name_snapshot,
                item.created_at,
                item.published_at,
            ]
            for item in queryset.order_by("title")
        )
        return ExportPayload(
            filename="publication-report.csv",
            headers=[
                "title",
                "status",
                "approval_status",
                "category",
                "author_name",
                "created_at",
                "published_at",
            ],
            rows=rows,
            metadata=ExportService._metadata(
                actor,
                "publication",
                {"start_date": start_date, "end_date": end_date},
            ),
        )

    @staticmethod
    def _certificate_export(actor, start_date, end_date) -> ExportPayload:
        queryset = Certificate.objects.select_related("user")
        if start_date:
            queryset = queryset.filter(issued_date__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(issued_date__date__lte=end_date)
        rows = (
            [
                item.certificate_code,
                item.full_name,
                item.certificate_title,
                item.status,
                item.issued_date,
                item.expiry_date,
            ]
            for item in queryset.order_by("certificate_code")
        )
        return ExportPayload(
            filename="certificate-report.csv",
            headers=[
                "certificate_code",
                "full_name",
                "certificate_title",
                "status",
                "issued_date",
                "expiry_date",
            ],
            rows=rows,
            metadata=ExportService._metadata(
                actor,
                "certificate",
                {"start_date": start_date, "end_date": end_date},
            ),
        )

    @staticmethod
    def _approval_export(actor, start_date, end_date) -> ExportPayload:
        queryset = ApprovalRequest.objects.select_related(
            "rule",
            "requested_by",
        )
        if start_date:
            queryset = queryset.filter(created_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__date__lte=end_date)
        rows = (
            [
                str(item.id),
                item.action_type,
                item.status,
                item.rule.rule_type if item.rule else "",
                item.requested_by.email if item.requested_by else "",
                item.created_at,
            ]
            for item in queryset.order_by("-created_at")
        )
        return ExportPayload(
            filename="approval-report.csv",
            headers=[
                "approval_request_id",
                "action_type",
                "status",
                "rule_type",
                "requested_by",
                "created_at",
            ],
            rows=rows,
            metadata=ExportService._metadata(
                actor,
                "approval",
                {"start_date": start_date, "end_date": end_date},
            ),
        )
