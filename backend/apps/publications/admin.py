from __future__ import annotations

from django.contrib import admin

from .models import (
    Publication,
    PublicationAttachment,
    PublicationCategory,
    PublicationReaction,
    PublicationReview,
    PublicationTag,
)


class PublicationAttachmentInline(admin.TabularInline):
    model = PublicationAttachment
    extra = 0
    fields = (
        "file",
        "original_filename",
        "file_size",
        "mime_type",
        "uploaded_by",
        "uploaded_at",
    )
    readonly_fields = (
        "original_filename",
        "file_size",
        "mime_type",
        "uploaded_at",
    )


class PublicationReviewInline(admin.TabularInline):
    model = PublicationReview
    extra = 0
    fields = (
        "reviewer",
        "decision",
        "comments",
        "revision_required",
        "reviewed_at",
    )
    readonly_fields = ("reviewed_at",)
    show_change_link = True


@admin.register(PublicationCategory)
class PublicationCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(PublicationTag)
class PublicationTagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "status",
        "approval_status",
        "committee_vote_count",
        "visibility",
        "allow_public_access",
        "published_at",
    )
    list_filter = (
        "status",
        "approval_status",
        "visibility",
        "allow_public_access",
        "category",
        "published_at",
    )
    search_fields = (
        "title",
        "abstract",
        "author_name_snapshot",
        "author_email_snapshot",
        "tags__name",
    )
    raw_id_fields = (
        "author_user",
        "author_member",
        "approval_request",
        "created_by",
        "updated_by",
    )
    readonly_fields = (
        "id",
        "public_id",
        "author_name_snapshot",
        "author_email_snapshot",
        "approval_status",
        "approval_request",
        "committee_vote_count",
        "committee_review_started_at",
        "final_reviewed_at",
        "submitted_at",
        "published_at",
        "archived_at",
        "created_at",
        "updated_at",
    )
    filter_horizontal = ("tags",)
    inlines = (PublicationAttachmentInline, PublicationReviewInline)


@admin.register(PublicationAttachment)
class PublicationAttachmentAdmin(admin.ModelAdmin):
    list_display = (
        "publication",
        "original_filename",
        "file_size",
        "mime_type",
        "uploaded_by",
        "uploaded_at",
    )
    list_filter = ("mime_type", "uploaded_at")
    search_fields = (
        "original_filename",
        "publication__title",
        "uploaded_by__email",
    )
    raw_id_fields = ("publication", "uploaded_by")
    readonly_fields = ("id", "uploaded_at", "file_size", "mime_type")


@admin.register(PublicationReaction)
class PublicationReactionAdmin(admin.ModelAdmin):
    list_display = ("publication", "member", "reaction_type", "created_at")
    list_filter = ("reaction_type", "created_at")
    search_fields = ("publication__title", "member__member_number")
    raw_id_fields = ("publication", "member")
    readonly_fields = ("id", "created_at")


@admin.register(PublicationReview)
class PublicationReviewAdmin(admin.ModelAdmin):
    list_display = (
        "publication",
        "reviewer",
        "decision",
        "revision_required",
        "reviewed_at",
    )
    list_filter = ("decision", "revision_required", "reviewed_at")
    search_fields = ("publication__title", "reviewer__email", "comments")
    raw_id_fields = ("publication", "reviewer")
    readonly_fields = ("id", "reviewed_at")
