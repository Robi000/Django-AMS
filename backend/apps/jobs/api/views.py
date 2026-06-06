from __future__ import annotations

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.jobs import selectors, services
from apps.jobs.models import JobCategory, JobLocation, JobPost

from .filters import JobPostFilter
from .permissions import JobPostPermission, JobTaxonomyPermission
from .serializers import (
    JobApplicationClickSerializer,
    JobCategorySerializer,
    JobLocationSerializer,
    JobPostCreateSerializer,
    JobPostDetailSerializer,
    JobPostListSerializer,
    JobPostUpdateSerializer,
    JobTransitionSerializer,
)


class JobPostViewSet(viewsets.ModelViewSet):
    """Association-controlled job board endpoints."""

    permission_classes = [JobPostPermission]
    filterset_class = JobPostFilter
    search_fields = (
        "title",
        "organization_name",
        "description",
        "category__name",
    )
    ordering_fields = (
        "published_at",
        "deadline",
        "created_at",
        "total_clicks",
    )
    ordering = ("-published_at", "-created_at")

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return JobPost.objects.none()
        return selectors.visible_jobs_for_user(self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return JobPostCreateSerializer
        if self.action in {"update", "partial_update"}:
            return JobPostUpdateSerializer
        if self.action in {"publish", "close", "archive"}:
            return JobTransitionSerializer
        if self.action == "list":
            return JobPostListSerializer
        return JobPostDetailSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = services.create_job_post(
            actor=request.user,
            **serializer.validated_data,
        )
        return Response(
            JobPostDetailSerializer(
                job, context=self.get_serializer_context()
            ).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        job = self.get_object()
        serializer = self.get_serializer(
            job, data=request.data, partial=partial
        )
        serializer.is_valid(raise_exception=True)
        updated = services.update_job_post(
            job=job,
            actor=request.user,
            **serializer.validated_data,
        )
        return Response(
            JobPostDetailSerializer(
                updated, context=self.get_serializer_context()
            ).data
        )

    @action(detail=True, methods=["post"])
    def publish(self, request, *args, **kwargs):
        job = services.publish_job_post(
            job=self.get_object(), actor=request.user
        )
        return Response(
            JobPostDetailSerializer(
                job, context=self.get_serializer_context()
            ).data
        )

    @action(detail=True, methods=["post"])
    def close(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = services.close_job_post(
            job=self.get_object(),
            actor=request.user,
            reason=serializer.validated_data.get("reason", ""),
        )
        return Response(
            JobPostDetailSerializer(
                job, context=self.get_serializer_context()
            ).data
        )

    @action(detail=True, methods=["post"])
    def archive(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = services.archive_job_post(
            job=self.get_object(),
            actor=request.user,
            reason=serializer.validated_data.get("reason", ""),
        )
        return Response(
            JobPostDetailSerializer(
                job, context=self.get_serializer_context()
            ).data
        )

    @action(detail=True, methods=["post"], url_path="track-click")
    def track_click(self, request, *args, **kwargs):
        click = services.record_job_click(
            job=self.get_object(),
            request=request,
            member=getattr(request.user, "member", None),
        )
        return Response(
            JobApplicationClickSerializer(click).data,
            status=status.HTTP_201_CREATED,
        )


class JobCategoryViewSet(viewsets.ModelViewSet):
    """Job category API."""

    queryset = JobCategory.objects.all()
    serializer_class = JobCategorySerializer
    permission_classes = [JobTaxonomyPermission]
    search_fields = ("name", "description")
    ordering_fields = ("name", "created_at")
    ordering = ("name",)


class JobLocationViewSet(viewsets.ModelViewSet):
    """Job location API."""

    queryset = JobLocation.objects.all()
    serializer_class = JobLocationSerializer
    permission_classes = [JobTaxonomyPermission]
    search_fields = ("country", "region", "city")
    ordering_fields = ("country", "city", "created_at")
    ordering = ("country", "city")
