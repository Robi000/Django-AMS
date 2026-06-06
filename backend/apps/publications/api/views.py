from __future__ import annotations

from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.publications import selectors, services
from apps.publications.models import (
    Publication,
    PublicationCategory,
    PublicationReaction,
    PublicationTag,
)

from .filters import PublicationFilter
from .permissions import (
    PublicationPermission,
    PublicationReactionPermission,
    PublicationTaxonomyPermission,
)
from .serializers import (
    ArchivePublicationSerializer,
    PublicationCategorySerializer,
    PublicationCreateSerializer,
    PublicationDetailSerializer,
    PublicationListSerializer,
    PublicationReactionSerializer,
    PublicationReactSerializer,
    PublicationTagSerializer,
    PublicationUpdateSerializer,
    RevisionRequestSerializer,
)


class PublicationViewSet(viewsets.ModelViewSet):
    """Governance-controlled publication endpoints."""

    permission_classes = [PublicationPermission]
    filterset_class = PublicationFilter
    search_fields = (
        "title",
        "abstract",
        "content",
        "author_name_snapshot",
        "author_email_snapshot",
        "tags__name",
        "category__name",
    )
    ordering_fields = ("published_at", "created_at", "title")
    ordering = ("-created_at",)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Publication.objects.none()
        return selectors.visible_publications_for_user(
            self.request.user
        ).annotate(reaction_count=Count("reactions", distinct=True))

    def get_serializer_class(self):
        if self.action == "create":
            return PublicationCreateSerializer
        if self.action in {"update", "partial_update"}:
            return PublicationUpdateSerializer
        if self.action == "request_revision":
            return RevisionRequestSerializer
        if self.action == "archive":
            return ArchivePublicationSerializer
        if self.action == "react":
            return PublicationReactSerializer
        if self.action == "list":
            return PublicationListSerializer
        return PublicationDetailSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        publication = services.create_publication(
            author_user=request.user,
            **serializer.validated_data,
        )
        output = PublicationDetailSerializer(
            publication,
            context=self.get_serializer_context(),
        )
        return Response(output.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        publication = self.get_object()
        serializer = self.get_serializer(
            publication,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        updated = services.update_draft_publication(
            publication=publication,
            actor=request.user,
            **serializer.validated_data,
        )
        output = PublicationDetailSerializer(
            updated,
            context=self.get_serializer_context(),
        )
        return Response(output.data)

    @action(detail=True, methods=["post"])
    def submit(self, request, *args, **kwargs):
        publication = self.get_object()
        submitted = services.submit_publication(
            publication=publication,
            submitted_by=request.user,
        )
        return Response(
            PublicationDetailSerializer(
                submitted,
                context=self.get_serializer_context(),
            ).data
        )

    @action(detail=True, methods=["post"], url_path="request-revision")
    def request_revision(self, request, *args, **kwargs):
        publication = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = services.request_revision(
            publication=publication,
            reviewer=request.user,
            notes=serializer.validated_data["notes"],
        )
        return Response(
            {"review_id": str(review.id), "status": publication.status},
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def archive(self, request, *args, **kwargs):
        publication = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        archived = services.archive_publication(
            publication=publication,
            actor=request.user,
            reason=serializer.validated_data.get("reason", ""),
        )
        return Response(
            PublicationDetailSerializer(
                archived,
                context=self.get_serializer_context(),
            ).data
        )

    @action(detail=True, methods=["post"])
    def react(self, request, *args, **kwargs):
        publication = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reaction = services.react_to_publication(
            publication=publication,
            member=getattr(request.user, "member", None),
            reaction_type=serializer.validated_data["reaction_type"],
        )
        return Response(
            PublicationReactionSerializer(reaction).data,
            status=status.HTTP_200_OK,
        )


class PublicationCategoryViewSet(viewsets.ModelViewSet):
    """Publication category API."""

    queryset = PublicationCategory.objects.all()
    serializer_class = PublicationCategorySerializer
    permission_classes = [PublicationTaxonomyPermission]
    search_fields = ("name", "description")
    ordering_fields = ("name", "created_at")
    ordering = ("name",)


class PublicationTagViewSet(viewsets.ModelViewSet):
    """Publication tag API."""

    queryset = PublicationTag.objects.all()
    serializer_class = PublicationTagSerializer
    permission_classes = [PublicationTaxonomyPermission]
    search_fields = ("name", "slug")
    ordering_fields = ("name", "created_at")
    ordering = ("name",)


class PublicationReactionViewSet(viewsets.ModelViewSet):
    """Publication reaction API scoped to the current member or governance."""

    serializer_class = PublicationReactionSerializer
    permission_classes = [PublicationReactionPermission]
    search_fields = ("publication__title", "member__member_number")
    ordering_fields = ("created_at", "reaction_type")
    ordering = ("-created_at",)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reaction = services.react_to_publication(
            publication=serializer.validated_data["publication"],
            member=getattr(request.user, "member", None),
            reaction_type=serializer.validated_data["reaction_type"],
        )
        return Response(
            self.get_serializer(reaction).data,
            status=status.HTTP_201_CREATED,
        )

    def get_queryset(self):
        queryset = PublicationReaction.objects.select_related(
            "publication",
            "member",
            "member__user",
        )
        user = self.request.user
        if getattr(user, "is_superuser", False) or getattr(
            user,
            "is_committee_member",
            False,
        ):
            return queryset
        member = getattr(user, "member", None)
        if member is None:
            return queryset.none()
        return queryset.filter(member=member)
