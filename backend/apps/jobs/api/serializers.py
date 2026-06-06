from __future__ import annotations

from rest_framework import serializers

from apps.accounts.api.serializers import UserSummarySerializer
from apps.jobs.models import (
    EmploymentType,
    ExperienceLevel,
    JobApplicationClick,
    JobCategory,
    JobLocation,
    JobPost,
    JobVisibility,
)


class JobCategorySerializer(serializers.ModelSerializer):
    """Job category representation."""

    class Meta:
        model = JobCategory
        fields = ("id", "name", "slug", "description", "is_active")


class JobLocationSerializer(serializers.ModelSerializer):
    """Job location representation."""

    class Meta:
        model = JobLocation
        fields = ("id", "country", "region", "city", "remote_allowed")


class JobApplicationClickSerializer(serializers.ModelSerializer):
    """Read-only click analytics event representation."""

    class Meta:
        model = JobApplicationClick
        fields = (
            "id",
            "job_post",
            "member",
            "ip_address",
            "user_agent",
            "clicked_at",
        )
        read_only_fields = fields


class JobPostListSerializer(serializers.ModelSerializer):
    """Compact job post serializer."""

    category = JobCategorySerializer(read_only=True)
    location = JobLocationSerializer(read_only=True)

    class Meta:
        model = JobPost
        fields = (
            "id",
            "public_id",
            "title",
            "slug",
            "organization_name",
            "employment_type",
            "experience_level",
            "category",
            "location",
            "status",
            "visibility",
            "deadline",
            "published_at",
            "closed_at",
            "archived_at",
            "total_clicks",
            "created_at",
        )


class JobPostDetailSerializer(JobPostListSerializer):
    """Detailed job post serializer with governance and application data."""

    created_by = UserSummarySerializer(read_only=True)
    updated_by = UserSummarySerializer(read_only=True)
    published_by = UserSummarySerializer(read_only=True)

    class Meta(JobPostListSerializer.Meta):
        fields = JobPostListSerializer.Meta.fields + (
            "description",
            "requirements",
            "responsibilities",
            "external_application_url",
            "application_email",
            "application_instructions",
            "created_by",
            "updated_by",
            "published_by",
            "updated_at",
        )
        read_only_fields = fields


class JobPostCreateSerializer(serializers.Serializer):
    """Committee job creation payload."""

    title = serializers.CharField(max_length=255)
    organization_name = serializers.CharField(max_length=255)
    description = serializers.CharField()
    requirements = serializers.CharField(required=False, allow_blank=True)
    responsibilities = serializers.CharField(required=False, allow_blank=True)
    employment_type = serializers.ChoiceField(
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
    )
    experience_level = serializers.ChoiceField(
        choices=ExperienceLevel.choices,
        default=ExperienceLevel.ANY,
    )
    category = serializers.PrimaryKeyRelatedField(
        queryset=JobCategory.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    location = serializers.PrimaryKeyRelatedField(
        queryset=JobLocation.objects.all(),
        required=False,
        allow_null=True,
    )
    external_application_url = serializers.URLField(
        required=False,
        allow_blank=True,
    )
    application_email = serializers.EmailField(
        required=False, allow_blank=True
    )
    application_instructions = serializers.CharField(
        required=False,
        allow_blank=True,
    )
    visibility = serializers.ChoiceField(
        choices=JobVisibility.choices,
        default=JobVisibility.PUBLIC,
    )
    deadline = serializers.DateTimeField(required=False, allow_null=True)


class JobPostUpdateSerializer(JobPostCreateSerializer):
    """Committee job update payload."""

    title = serializers.CharField(max_length=255, required=False)
    organization_name = serializers.CharField(max_length=255, required=False)
    description = serializers.CharField(required=False)


class JobTransitionSerializer(serializers.Serializer):
    """Optional transition reason payload."""

    reason = serializers.CharField(required=False, allow_blank=True)
