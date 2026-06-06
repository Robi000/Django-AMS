from django.contrib import admin

from .models import (
    ApprovalAuditTrail,
    ApprovalOutcome,
    ApprovalRequest,
    ApprovalRule,
    ApprovalVote,
)


@admin.register(ApprovalRule)
class ApprovalRuleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "action_type",
        "rule_type",
        "required_approvals",
        "is_active",
    )
    list_filter = ("action_type", "rule_type", "is_active")
    search_fields = ("name", "action_type")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ApprovalRequest)
class ApprovalRequestAdmin(admin.ModelAdmin):
    list_display = (
        "action_type",
        "status",
        "requested_by",
        "content_type",
        "object_id",
        "created_at",
    )
    list_filter = ("action_type", "status", "content_type")
    search_fields = ("object_id", "requested_by__email")
    raw_id_fields = ("rule", "requested_by")
    readonly_fields = ("id", "content_type", "object_id", "created_at")


@admin.register(ApprovalVote)
class ApprovalVoteAdmin(admin.ModelAdmin):
    list_display = (
        "approval_request",
        "voter",
        "decision",
        "committee_position",
        "timestamp",
    )
    list_filter = ("decision", "committee_position", "timestamp")
    search_fields = ("voter__email", "comments")
    raw_id_fields = ("approval_request", "voter")
    readonly_fields = (
        "id",
        "approval_request",
        "voter",
        "decision",
        "committee_position",
        "comments",
        "timestamp",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ApprovalOutcome)
class ApprovalOutcomeAdmin(admin.ModelAdmin):
    list_display = (
        "approval_request",
        "final_status",
        "resolved_by",
        "resolved_at",
    )
    list_filter = ("final_status", "resolved_at")
    search_fields = ("approval_request__object_id", "outcome_reason")
    raw_id_fields = ("approval_request", "resolved_by")
    readonly_fields = (
        "id",
        "approval_request",
        "final_status",
        "resolved_at",
        "resolved_by",
        "outcome_reason",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ApprovalAuditTrail)
class ApprovalAuditTrailAdmin(admin.ModelAdmin):
    list_display = ("approval_request", "action", "actor", "timestamp")
    list_filter = ("action", "timestamp")
    search_fields = ("approval_request__object_id", "actor__email")
    raw_id_fields = ("approval_request", "actor")
    readonly_fields = (
        "id",
        "approval_request",
        "action",
        "actor",
        "timestamp",
        "metadata",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
