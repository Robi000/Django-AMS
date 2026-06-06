from __future__ import annotations

from rest_framework import serializers

from apps.accounts.api.serializers import UserSummarySerializer
from apps.documents.models import (
    Document,
    DocumentAccessRule,
    DocumentCategory,
    DocumentDepartmentTag,
    DocumentVersion,
    DocumentVisibilityLevel,
)
from apps.members.models import MembershipType


class DocumentCategorySerializer(serializers.ModelSerializer):
    """Controlled document category representation."""

    class Meta:
        model = DocumentCategory
        fields = ("id", "name", "description", "is_active")


class DocumentDepartmentTagSerializer(serializers.ModelSerializer):
    """Controlled document department tag representation."""

    class Meta:
        model = DocumentDepartmentTag
        fields = ("id", "name")


class DocumentVersionSerializer(serializers.ModelSerializer):
    """Read-only immutable version representation without raw file URLs."""

    uploaded_by = UserSummarySerializer(read_only=True)

    class Meta:
        model = DocumentVersion
        fields = (
            "id",
            "version_number",
            "file_name",
            "file_hash",
            "change_summary",
            "uploaded_by",
            "uploaded_at",
            "is_active_version",
        )
        read_only_fields = fields


class DocumentAccessRuleSerializer(serializers.ModelSerializer):
    """Document access policy serializer for committee configuration."""

    allowed_membership_types = serializers.PrimaryKeyRelatedField(
        queryset=MembershipType.objects.all(),
        many=True,
        required=False,
    )
    allowed_committee_positions = serializers.ListField(
        child=serializers.CharField(max_length=32),
        required=False,
    )

    class Meta:
        model = DocumentAccessRule
        fields = (
            "visibility_level",
            "allowed_membership_types",
            "allowed_committee_positions",
            "allow_download",
            "allow_version_history",
        )

    def validate_visibility_level(self, value):
        """Validate access level explicitly for API callers."""
        valid_values = {
            choice[0] for choice in DocumentVisibilityLevel.choices
        }
        if value not in valid_values:
            raise serializers.ValidationError("Invalid visibility level.")
        return value


class DocumentSerializer(serializers.ModelSerializer):
    """Document detail serializer with nested metadata and versions."""

    category = DocumentCategorySerializer(read_only=True)
    department_tags = DocumentDepartmentTagSerializer(
        many=True, read_only=True
    )
    owner = UserSummarySerializer(read_only=True)
    current_version = DocumentVersionSerializer(read_only=True)
    versions = DocumentVersionSerializer(many=True, read_only=True)
    access_rule = DocumentAccessRuleSerializer(read_only=True)

    class Meta:
        model = Document
        fields = (
            "id",
            "document_number",
            "title",
            "description",
            "category",
            "department_tags",
            "owner",
            "status",
            "current_version",
            "versions",
            "requires_approval",
            "access_rule",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class DocumentListSerializer(serializers.ModelSerializer):
    """Compact document list representation."""

    category = DocumentCategorySerializer(read_only=True)
    owner = UserSummarySerializer(read_only=True)
    current_version = DocumentVersionSerializer(read_only=True)

    class Meta:
        model = Document
        fields = (
            "id",
            "document_number",
            "title",
            "category",
            "owner",
            "status",
            "current_version",
            "requires_approval",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class DocumentCreateSerializer(serializers.Serializer):
    """Committee document creation payload."""

    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    category = serializers.PrimaryKeyRelatedField(
        queryset=DocumentCategory.objects.filter(is_active=True)
    )
    department_tags = serializers.PrimaryKeyRelatedField(
        queryset=DocumentDepartmentTag.objects.all(),
        many=True,
        required=False,
    )
    file = serializers.FileField(write_only=True)
    change_summary = serializers.CharField(required=False, allow_blank=True)
    requires_approval = serializers.BooleanField(default=True)
    visibility_level = serializers.ChoiceField(
        choices=DocumentVisibilityLevel.choices,
        default=DocumentVisibilityLevel.COMMITTEE_ONLY,
    )
    allow_download = serializers.BooleanField(default=True)
    allow_version_history = serializers.BooleanField(default=False)


class DocumentUpdateSerializer(serializers.Serializer):
    """Committee document metadata update payload."""

    title = serializers.CharField(max_length=255, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    category = serializers.PrimaryKeyRelatedField(
        queryset=DocumentCategory.objects.filter(is_active=True),
        required=False,
    )
    department_tags = serializers.PrimaryKeyRelatedField(
        queryset=DocumentDepartmentTag.objects.all(),
        many=True,
        required=False,
    )


class DocumentVersionUploadSerializer(serializers.Serializer):
    """Payload for uploading a new immutable document version."""

    file = serializers.FileField(write_only=True)
    change_summary = serializers.CharField(required=False, allow_blank=True)
