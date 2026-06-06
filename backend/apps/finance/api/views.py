from __future__ import annotations

from django.http import FileResponse
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.approvals.models import ApprovalRequest, ApprovalRule
from apps.approvals.services import vote_submission_service
from apps.finance import selectors
from apps.finance.models import (
    BalanceMovement,
    BalanceSnapshot,
    BankAccount,
    ExpenseTransaction,
    FinanceAuditLog,
    FinanceCategory,
    FinancialAttachment,
    IncomeTransaction,
    InterestAdjustment,
    Receipt,
)
from apps.finance.services import (
    ExpenseService,
    FinanceAuditService,
    IncomeService,
    ReceiptService,
    SnapshotService,
)
from apps.finance.services.approval_service import FinanceApprovalService
from apps.finance.services.governance_validation_service import (
    GovernanceValidationService,
)

from .filters import (
    BalanceSnapshotFilter,
    ExpenseTransactionFilter,
    FinancialAttachmentFilter,
    IncomeTransactionFilter,
)
from .permissions import FinanceAttachmentPermission, FinancePermission
from .serializers import (
    BalanceMovementSerializer,
    BalanceSnapshotGenerateSerializer,
    BalanceSnapshotSerializer,
    BalanceSummaryQuerySerializer,
    BankAccountSerializer,
    ExpenseTransactionSerializer,
    FinanceAuditLogSerializer,
    FinanceCategorySerializer,
    FinancePendingApprovalSerializer,
    FinanceVoteSerializer,
    FinancialAttachmentSerializer,
    IncomeTransactionSerializer,
    InterestAdjustmentSerializer,
    ReceiptSerializer,
)


class FinanceCategoryViewSet(viewsets.ModelViewSet):
    """Finance category taxonomy API."""

    queryset = FinanceCategory.objects.all()
    serializer_class = FinanceCategorySerializer
    permission_classes = [FinancePermission]
    search_fields = ("name", "description")
    ordering_fields = ("name", "transaction_type", "created_at")
    ordering = ("transaction_type", "name")


class BankAccountViewSet(viewsets.ModelViewSet):
    """Association bank account API."""

    queryset = BankAccount.objects.all()
    serializer_class = BankAccountSerializer
    permission_classes = [FinancePermission]
    search_fields = ("bank_name", "account_name", "account_number_masked")
    ordering_fields = ("bank_name", "account_name", "current_balance")
    ordering = ("bank_name", "account_name")

    @action(detail=True, methods=["get"])
    def balance(self, request, *args, **kwargs):
        """Return stored and recomputed balance values."""
        return Response(selectors.get_bank_balance(self.get_object()))


class IncomeTransactionViewSet(viewsets.ModelViewSet):
    """Income transaction API."""

    serializer_class = IncomeTransactionSerializer
    permission_classes = [FinancePermission]
    filterset_class = IncomeTransactionFilter
    search_fields = (
        "transaction_code",
        "payer_name",
        "reference_number",
        "fs_number",
        "tin_number",
        "related_member__member_number",
    )
    ordering_fields = ("payment_date", "created_at", "amount", "status")
    ordering = ("-payment_date", "-created_at")

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return IncomeTransaction.objects.none()
        return selectors.income_queryset()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        income = IncomeService.create_income(
            actor=request.user,
            **serializer.validated_data,
        )
        return Response(
            self.get_serializer(income).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def verify(self, request, *args, **kwargs):
        """Verify income before finalization."""
        income = IncomeService.verify_income(
            income=self.get_object(),
            actor=request.user,
        )
        return Response(self.get_serializer(income).data)

    @action(detail=True, methods=["post"])
    def finalize(self, request, *args, **kwargs):
        """Finalize income and apply balance."""
        income = IncomeService.finalize_income(
            income=self.get_object(),
            actor=request.user,
        )
        return Response(self.get_serializer(income).data)


class ExpenseTransactionViewSet(viewsets.ModelViewSet):
    """Expense transaction API."""

    serializer_class = ExpenseTransactionSerializer
    permission_classes = [FinancePermission]
    filterset_class = ExpenseTransactionFilter
    search_fields = (
        "transaction_code",
        "receiver_name",
        "contract_number",
        "approval_document_number",
        "reason",
    )
    ordering_fields = ("created_at", "amount", "status", "finalized_at")
    ordering = ("-created_at",)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ExpenseTransaction.objects.none()
        return selectors.expense_queryset()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        expense = ExpenseService.create_expense(
            actor=request.user,
            submit_for_approval=False,
            **serializer.validated_data,
        )
        return Response(
            self.get_serializer(expense).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="submit-approval")
    def submit_approval(self, request, *args, **kwargs):
        """Submit a draft expense for approval."""
        approval_request = FinanceApprovalService.submit_expense(
            expense=self.get_object(),
            requested_by=request.user,
        )
        return Response(
            {
                "approval_request_id": str(approval_request.id),
                "status": approval_request.status,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="generate-receipt")
    def generate_receipt(self, request, *args, **kwargs):
        """Generate an optional immutable expense receipt."""
        receipt = ReceiptService.generate_for_expense(
            expense=self.get_object(),
            generated_by=request.user,
        )
        return Response(ReceiptSerializer(receipt).data)


class InterestAdjustmentViewSet(viewsets.ModelViewSet):
    """Interest/correction adjustment API."""

    queryset = InterestAdjustment.objects.select_related(
        "bank_account",
        "created_by",
    )
    serializer_class = InterestAdjustmentSerializer
    permission_classes = [FinancePermission]
    search_fields = ("reason",)
    ordering_fields = ("adjustment_date", "created_at", "amount", "status")
    ordering = ("-adjustment_date", "-created_at")

    def perform_create(self, serializer):
        adjustment = serializer.save(created_by=self.request.user)
        FinanceApprovalService.submit_interest_adjustment(
            adjustment=adjustment,
            requested_by=self.request.user,
        )


class ReceiptViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only receipt API."""

    queryset = Receipt.objects.select_related("generated_by")
    serializer_class = ReceiptSerializer
    permission_classes = [FinancePermission]
    search_fields = ("receipt_number",)
    ordering_fields = ("generated_at", "receipt_number")
    ordering = ("-generated_at",)

    @action(detail=True, methods=["get"])
    def download(self, request, *args, **kwargs):
        """Retrieve receipt file when generated, otherwise metadata."""
        receipt = self.get_object()
        if receipt.pdf_file:
            return FileResponse(
                receipt.pdf_file.open("rb"),
                as_attachment=True,
                filename=f"{receipt.receipt_number}.pdf",
            )
        return Response(self.get_serializer(receipt).data)


class BalanceSnapshotViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only monthly snapshot API."""

    queryset = BalanceSnapshot.objects.select_related("bank_account")
    serializer_class = BalanceSnapshotSerializer
    permission_classes = [FinancePermission]
    filterset_class = BalanceSnapshotFilter
    ordering_fields = ("snapshot_date", "closing_balance")
    ordering = ("-snapshot_date",)

    @action(detail=False, methods=["post"], url_path="generate-monthly")
    def generate_monthly(self, request, *args, **kwargs):
        """Generate a monthly snapshot for one bank account."""
        serializer = BalanceSnapshotGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        snapshot = SnapshotService.generate_monthly_snapshot(
            **serializer.validated_data
        )
        return Response(
            self.get_serializer(snapshot).data,
            status=status.HTTP_201_CREATED,
        )


class BalanceMovementViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only balance movement audit API."""

    queryset = BalanceMovement.objects.select_related(
        "bank_account",
        "created_by",
        "income_transaction",
        "expense_transaction",
        "interest_adjustment",
    )
    serializer_class = BalanceMovementSerializer
    permission_classes = [FinancePermission]
    ordering_fields = ("created_at", "amount", "movement_type")
    ordering = ("-created_at",)


class FinanceAuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only immutable finance audit API."""

    queryset = FinanceAuditLog.objects.select_related(
        "actor",
        "bank_account",
        "income_transaction",
        "expense_transaction",
        "interest_adjustment",
        "receipt",
        "approval_request",
    )
    serializer_class = FinanceAuditLogSerializer
    permission_classes = [FinancePermission]
    search_fields = ("action",)
    ordering_fields = ("timestamp", "action")
    ordering = ("-timestamp",)


class FinanceWorkflowViewSet(viewsets.ViewSet):
    """Finance workflow endpoints over the approval engine."""

    permission_classes = [FinancePermission]
    serializer_class = FinancePendingApprovalSerializer

    @extend_schema(
        tags=["Finance"],
        summary="List pending finance approvals",
        responses={200: FinancePendingApprovalSerializer(many=True)},
    )
    @action(detail=False, methods=["get"], url_path="pending-approvals")
    def pending_approvals(self, request, *args, **kwargs):
        """List pending finance approval requests."""
        queryset = ApprovalRequest.objects.filter(
            action_type=ApprovalRule.ActionType.FINANCE_TRANSACTION,
            status="pending",
        ).select_related("requested_by", "rule", "content_type")
        serializer = FinancePendingApprovalSerializer(
            queryset,
            many=True,
            context={"request": request},
        )
        return Response(serializer.data)

    @extend_schema(
        tags=["Finance"],
        summary="Submit finance approval vote",
        request=FinanceVoteSerializer,
        responses={201: OpenApiTypes.OBJECT},
    )
    @action(detail=False, methods=["post"])
    def vote(self, request, *args, **kwargs):
        """Submit a finance approval vote."""
        GovernanceValidationService.validate_finance_voter(request.user)
        serializer = FinanceVoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vote = vote_submission_service(
            approval_request=serializer.validated_data["approval_request"],
            voter=request.user,
            decision=serializer.validated_data["decision"],
            comments=serializer.validated_data.get("comments", ""),
        )
        FinanceAuditService.log_event(
            action="approval_vote",
            actor=request.user,
            approval_request=vote.approval_request,
            metadata={
                "decision": vote.decision,
                "committee_position": vote.committee_position,
            },
        )
        return Response(
            {
                "approval_request": str(vote.approval_request_id),
                "decision": vote.decision,
                "committee_position": vote.committee_position,
            },
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        tags=["Finance"],
        summary="List finalized finance records",
        responses={200: OpenApiTypes.OBJECT},
    )
    @action(detail=False, methods=["get"], url_path="finalized-records")
    def finalized_records(self, request, *args, **kwargs):
        """Return finalized income and expense transaction summaries."""
        incomes = IncomeTransaction.objects.filter(status="finalized")
        expenses = ExpenseTransaction.objects.filter(status="finalized")
        return Response(
            {
                "income": IncomeTransactionSerializer(
                    incomes,
                    many=True,
                    context={"request": request},
                ).data,
                "expenses": ExpenseTransactionSerializer(
                    expenses,
                    many=True,
                    context={"request": request},
                ).data,
            }
        )

    @extend_schema(
        tags=["Finance"],
        summary="Finance balance summary",
        responses={200: OpenApiTypes.OBJECT},
    )
    @action(detail=False, methods=["get"], url_path="balance-summary")
    def balance_summary(self, request, *args, **kwargs):
        """Return balance summary and optional monthly totals."""
        serializer = BalanceSummaryQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        bank_account = serializer.validated_data.get("bank_account")
        today = timezone.localdate()
        start_date = serializer.validated_data.get(
            "start_date",
            today.replace(day=1),
        )
        end_date = serializer.validated_data.get("end_date", today)
        if bank_account is not None:
            balances = [selectors.get_bank_balance(bank_account)]
        else:
            balances = [
                selectors.get_bank_balance(account)
                for account in BankAccount.objects.filter(is_active=True)
            ]
        return Response(
            {
                "balances": balances,
                "summary": selectors.get_monthly_summary(
                    bank_account=bank_account,
                    start_date=start_date,
                    end_date=end_date,
                ),
            }
        )


class FinancialAttachmentViewSet(viewsets.ModelViewSet):
    """Private finance attachment API with streamed downloads."""

    queryset = FinancialAttachment.objects.select_related(
        "uploaded_by",
        "related_income",
        "related_expense",
    )
    serializer_class = FinancialAttachmentSerializer
    permission_classes = [FinanceAttachmentPermission]
    filterset_class = FinancialAttachmentFilter
    search_fields = (
        "related_income__transaction_code",
        "related_expense__transaction_code",
    )
    ordering_fields = ("uploaded_at", "attachment_type")
    ordering = ("-uploaded_at",)

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)

    @action(detail=True, methods=["get"])
    def download(self, request, *args, **kwargs):
        """Stream a private finance attachment without exposing media URLs."""
        attachment = self.get_object()
        return FileResponse(
            attachment.uploaded_file.open("rb"),
            as_attachment=True,
            filename=attachment.file_name,
        )
