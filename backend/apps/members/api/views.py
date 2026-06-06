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
)
from .permissions import IsMemberOrOwner, IsSuperAdminOrReadOnly
from .serializers import (
    MemberDocumentSerializer,
    MemberSerializer,
    MembershipApplicationSerializer,
    MembershipRenewalSerializer,
    MembershipTypeSerializer,
)


class MembershipTypeViewSet(viewsets.ModelViewSet):
    """Membership type catalogue; writes are super-admin only."""

    queryset = MembershipType.objects.all()
    serializer_class = MembershipTypeSerializer
    permission_classes = [IsSuperAdminOrReadOnly]
    search_fields = ("name",)
    ordering_fields = ("created_at", "name", "fee_amount")
    ordering = ("name",)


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
            .prefetch_related("documents")
            .all()
        )
        if getattr(self, "swagger_fake_view", False):
            return queryset.none()

        user = self.request.user
        if not getattr(user, "is_authenticated", False):
            return queryset.none()
        if is_super_admin(user) or is_committee_member(user):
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
