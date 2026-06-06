from __future__ import annotations

from rest_framework import generics, status
from rest_framework.response import Response

from apps.approvals.models import ApprovalAuditTrail, ApprovalRequest
from apps.core.choices import ApprovalStatus
from apps.core.utils.permissions import is_committee_member, is_super_admin

from .permissions import (
    CanViewApprovalAudit,
    CanViewApprovalRecords,
    CanVoteOnApprovals,
)
from .serializers import (
    ApprovalAuditTrailSerializer,
    ApprovalRequestSerializer,
    ApprovalVoteSerializer,
    VoteSubmissionSerializer,
)


class ApprovalQuerysetMixin:
    """Scope approval requests by governance authority or ownership."""

    def get_approval_queryset(self):
        queryset = (
            ApprovalRequest.objects.select_related(
                "rule",
                "requested_by",
                "requested_by__profile",
                "content_type",
            )
            .prefetch_related(
                "votes",
                "votes__voter",
                "votes__voter__profile",
                "audit_trail",
            )
            .all()
        )
        if getattr(self, "swagger_fake_view", False):
            return queryset.none()

        user = self.request.user
        if not getattr(user, "is_authenticated", False):
            return queryset.none()
        if is_super_admin(user) or is_committee_member(user):
            return queryset
        return queryset.filter(requested_by=user)


class PendingApprovalsView(ApprovalQuerysetMixin, generics.ListAPIView):
    """List pending approval requests visible to the current user."""

    serializer_class = ApprovalRequestSerializer
    permission_classes = [CanViewApprovalRecords]
    search_fields = ("object_id", "requested_by__email", "action_type")
    ordering_fields = ("created_at", "status", "action_type")
    ordering = ("-created_at",)

    def get_queryset(self):
        return self.get_approval_queryset().filter(
            status=ApprovalStatus.PENDING
        )


class VoteView(generics.CreateAPIView):
    """Submit an immutable vote through the approval rule engine."""

    serializer_class = VoteSubmissionSerializer
    permission_classes = [CanVoteOnApprovals]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vote = serializer.save()
        return Response(
            ApprovalVoteSerializer(vote).data,
            status=status.HTTP_201_CREATED,
        )


class ApprovalHistoryView(ApprovalQuerysetMixin, generics.ListAPIView):
    """List approval history visible to the current user."""

    serializer_class = ApprovalRequestSerializer
    permission_classes = [CanViewApprovalRecords]
    search_fields = ("object_id", "requested_by__email", "action_type")
    ordering_fields = ("created_at", "status", "action_type")
    ordering = ("-created_at",)

    def get_queryset(self):
        return self.get_approval_queryset()


class ApprovalAuditLogsView(generics.ListAPIView):
    """List immutable approval audit events for governance users."""

    serializer_class = ApprovalAuditTrailSerializer
    permission_classes = [CanViewApprovalAudit]
    search_fields = ("approval_request__object_id", "actor__email", "action")
    ordering_fields = ("timestamp", "action")
    ordering = ("-timestamp",)

    def get_queryset(self):
        return ApprovalAuditTrail.objects.select_related(
            "approval_request",
            "actor",
            "actor__profile",
        )
