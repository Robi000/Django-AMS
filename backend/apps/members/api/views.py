from __future__ import annotations

from django.db.models import Q
from rest_framework import viewsets

from apps.core.utils.permissions import is_committee_member, is_super_admin
from apps.members import services
from apps.members.models import (
    Member,
    MemberDocument,
    MembershipApplication,
    MembershipRenewal,
    MembershipType,
    PaymentStatus,
)

from .filters import (
    MemberFilter,
    MembershipApplicationFilter,
    MembershipRenewalFilter,
    MembershipTypeFilter,
)
from .permissions import (
    CanManageMembershipTypes,
    IsMemberOrOwner,
    can_manage_membership_types,
)
from .serializers import (
    MemberDocumentSerializer,
    MemberSerializer,
    MembershipApplicationSerializer,
    MembershipRenewalSerializer,
    MembershipTypeSerializer,
)


class MembershipTypeViewSet(viewsets.ModelViewSet):
    """Membership type catalogue backed by configurable database records."""

    serializer_class = MembershipTypeSerializer
    permission_classes = [CanManageMembershipTypes]
    filterset_class = MembershipTypeFilter
    search_fields = ("name", "description")
    ordering_fields = (
        "created_at",
        "display_order",
        "name",
        "fee_amount",
        "validity_period_months",
        "is_active",
        "requires_payment",
    )
    ordering = ("display_order", "name")

    def get_queryset(self):
        user = self.request.user

        if can_manage_membership_types(user):
            return MembershipType.all_objects.all()

        return MembershipType.objects.filter(is_active=True)

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            updated_by=self.request.user,
        )

    def perform_update(self, serializer):
        instance = serializer.save(updated_by=self.request.user)
        if instance.is_deleted and instance.is_active:
            instance.restore()

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.updated_by = self.request.user
        instance.save(update_fields=["is_active", "updated_by", "updated_at"])
        instance.delete()


class MembershipApplicationViewSet(viewsets.ModelViewSet):
    """Application endpoints filtered to owner unless governance user."""

    serializer_class = MembershipApplicationSerializer
    permission_classes = [IsMemberOrOwner]
    filterset_class = MembershipApplicationFilter
    search_fields = (
        "professional_background",
        "applicant__email",
        "applicant__profile__first_name",
        "applicant__profile__last_name",
    )
    ordering_fields = ("created_at", "submitted_at", "status")
    ordering = ("-submitted_at",)

    def get_queryset(self):
        queryset = (
            MembershipApplication.objects.select_related(
                "applicant",
                "applicant__profile",
                "membership_type",
            )
            .prefetch_related(
                "documents",
                "approval_requests",
                "approval_requests__rule",
                "approval_requests__votes",
                "approval_requests__votes__voter",
                "approval_requests__votes__voter__profile",
                "approval_requests__outcome",
                "approval_requests__outcome__resolved_by",
                "approval_requests__outcome__resolved_by__profile",
            )
            .all()
        )
        if getattr(self, "swagger_fake_view", False):
            return queryset.none()

        user = self.request.user
        if not getattr(user, "is_authenticated", False):
            return queryset.none()
        if is_super_admin(user) or is_committee_member(user):
            services.backfill_missing_application_approval_requests(queryset)
            return queryset
        return queryset.filter(applicant=user)

    def perform_create(self, serializer):
        serializer.save()


class MemberViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only member directory with owner scoping for regular users."""

    serializer_class = MemberSerializer
    permission_classes = [IsMemberOrOwner]
    filterset_class = MemberFilter
    search_fields = (
        "member_number",
        "user__email",
        "user__profile__first_name",
        "user__profile__last_name",
    )
    ordering_fields = ("created_at", "expiry_date", "status")
    ordering = ("member_number",)

    def get_queryset(self):
        queryset = (
            Member.objects.select_related(
                "user",
                "user__profile",
                "membership_type",
            )
            .prefetch_related("documents", "renewals", "status_history")
            .all()
        )
        if getattr(self, "swagger_fake_view", False):
            return queryset.none()

        user = self.request.user
        if not getattr(user, "is_authenticated", False):
            return queryset.none()
        if is_super_admin(user) or is_committee_member(user):
            return queryset
        return queryset.filter(user=user)


class MemberDocumentViewSet(viewsets.ModelViewSet):
    """Document endpoints scoped to owned memberships/applications."""

    serializer_class = MemberDocumentSerializer
    permission_classes = [IsMemberOrOwner]
    search_fields = (
        "document_type",
        "member__member_number",
        "application__applicant__email",
    )
    ordering_fields = ("created_at", "verified_status")
    ordering = ("-created_at",)

    def get_queryset(self):
        queryset = MemberDocument.objects.select_related(
            "member",
            "member__user",
            "application",
            "application__applicant",
        )
        if getattr(self, "swagger_fake_view", False):
            return queryset.none()

        user = self.request.user
        if not getattr(user, "is_authenticated", False):
            return queryset.none()
        if is_super_admin(user) or is_committee_member(user):
            return queryset
        return queryset.filter(
            Q(member__user=user) | Q(application__applicant=user)
        )

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            updated_by=self.request.user,
        )


class MembershipRenewalViewSet(viewsets.ModelViewSet):
    """Renewal endpoints; creation delegates to membership services."""

    serializer_class = MembershipRenewalSerializer
    permission_classes = [IsMemberOrOwner]
    filterset_class = MembershipRenewalFilter
    search_fields = ("member__member_number", "member__user__email")
    ordering_fields = ("created_at", "payment_status", "renewal_status")
    ordering = ("-created_at",)

    def get_queryset(self):
        queryset = MembershipRenewal.objects.select_related(
            "member",
            "member__user",
            "member__membership_type",
        )
        if getattr(self, "swagger_fake_view", False):
            return queryset.none()

        user = self.request.user
        if not getattr(user, "is_authenticated", False):
            return queryset.none()
        if is_super_admin(user) or is_committee_member(user):
            return queryset
        return queryset.filter(member__user=user)

    def perform_create(self, serializer):
        member = serializer.validated_data["member"]
        self.check_object_permissions(self.request, member)
        services.renew_membership(
            member=member,
            payment_status=serializer.validated_data.get(
                "payment_status",
                PaymentStatus.PAID,
            ),
            changed_by=self.request.user,
        )
