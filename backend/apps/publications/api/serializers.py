from __future__ import annotations

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.api.serializers import UserSummarySerializer
from apps.publications import services
from apps.publications.models import (
    Publication,
    PublicationAttachment,
    PublicationCategory,
    PublicationReaction,
    PublicationReview,
    PublicationTag,
    ReactionType,
)


class PublicationCategorySerializer(serializers.ModelSerializer):
    """Publication category representation."""

    class Meta:
        model = PublicationCategory
        fields = ("id", "name", "slug", "description", "is_active")


class PublicationTagSerializer(serializers.ModelSerializer):
    """Publication tag representation."""

    class Meta:
        model = PublicationTag
        fields = ("id", "name", "slug")


class PublicationAttachmentSerializer(serializers.ModelSerializer):
    """Publication attachment representation with retained metadata."""

    uploaded_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = PublicationAttachment
        fields = (
            "id",
            "file",
            "uploaded_by",
            "uploaded_at",
            "original_filename",
            "file_size",
            "mime_type",
        )
        read_only_fields = (
            "id",
            "uploaded_by",
            "uploaded_at",
            "original_filename",
            "file_size",
            "mime_type",
        )


class PublicationReviewSerializer(serializers.ModelSerializer):
    """Committee moderation-note serializer."""

    reviewer = UserSummarySerializer(read_only=True)

    class Meta:
        model = PublicationReview
        fields = (
            "id",
            "reviewer",
            "decision",
            "comments",
            "reviewed_at",
            "revision_required",
        )
        read_only_fields = fields


class PublicationReactionSerializer(serializers.ModelSerializer):
    """Reaction serializer for professional member reactions."""

    class Meta:
        model = PublicationReaction
        fields = ("id", "publication", "member", "reaction_type", "created_at")
        read_only_fields = ("id", "member", "created_at")


class PublicationListSerializer(serializers.ModelSerializer):
    """Compact publication list serializer."""

    category = PublicationCategorySerializer(read_only=True)
    tags = PublicationTagSerializer(many=True, read_only=True)
    approval_progress = serializers.SerializerMethodField()
    reaction_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Publication
        fields = (
            "id",
            "public_id",
            "title",
            "slug",
            "abstract",
            "category",
            "tags",
            "author_name_snapshot",
            "status",
            "approval_status",
            "approval_progress",
            "committee_vote_count",
            "visibility",
            "allow_public_access",
            "published_at",
            "created_at",
            "reaction_count",
        )

    def get_approval_progress(self, obj) -> dict[str, int | str | None]:
        return services.approval_progress(obj)


class PublicationDetailSerializer(PublicationListSerializer):
    """Detailed publication serializer with nested governance metadata."""

    attachments = PublicationAttachmentSerializer(many=True, read_only=True)
    reviews = PublicationReviewSerializer(many=True, read_only=True)
    author_user = UserSummarySerializer(read_only=True)
    approval_outcome = serializers.SerializerMethodField()

    class Meta(PublicationListSerializer.Meta):
        fields = PublicationListSerializer.Meta.fields + (
            "content",
            "author_user",
            "author_email_snapshot",
            "approval_request",
            "approval_outcome",
            "committee_review_started_at",
            "final_reviewed_at",
            "revision_requested",
            "revision_notes",
            "current_revision_number",
            "submitted_at",
            "archived_at",
            "updated_at",
            "attachments",
            "reviews",
        )
        read_only_fields = fields

    @extend_schema_field(serializers.DictField)
    def get_approval_outcome(self, obj) -> dict[str, object] | None:
        request = obj.approval_request
        if request is None or not hasattr(request, "outcome"):
            return None
        outcome = request.outcome
        return {
            "final_status": outcome.final_status,
            "resolved_at": outcome.resolved_at,
            "outcome_reason": outcome.outcome_reason,
        }


class PublicationCreateSerializer(serializers.Serializer):
    """Publication draft creation payload."""

    title = serializers.CharField(max_length=255)
    abstract = serializers.CharField()
    content = serializers.CharField()
    category = serializers.PrimaryKeyRelatedField(
        queryset=PublicationCategory.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    tags = serializers.PrimaryKeyRelatedField(
        queryset=PublicationTag.objects.all(),
        many=True,
        required=False,
    )
    visibility = serializers.ChoiceField(
        choices=Publication._meta.get_field("visibility").choices,
        required=False,
    )
    allow_public_access = serializers.BooleanField(required=False)
    attachments = serializers.ListField(
        child=serializers.FileField(),
        required=False,
        write_only=True,
    )


class PublicationUpdateSerializer(PublicationCreateSerializer):
    """Publication update payload for draft or revision state."""

    title = serializers.CharField(max_length=255, required=False)
    abstract = serializers.CharField(required=False)
    content = serializers.CharField(required=False)


class RevisionRequestSerializer(serializers.Serializer):
    """Committee revision request payload."""

    notes = serializers.CharField()


class ArchivePublicationSerializer(serializers.Serializer):
    """Committee archive payload."""

    reason = serializers.CharField(required=False, allow_blank=True)


class PublicationReactSerializer(serializers.Serializer):
    """Member publication reaction payload."""

    reaction_type = serializers.ChoiceField(
        choices=ReactionType.choices,
        default=ReactionType.USEFUL,
    )
