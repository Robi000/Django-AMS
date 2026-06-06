from __future__ import annotations

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError

from . import services
from .models import (
    Document,
    DocumentAccessLog,
    DocumentAccessRule,
    DocumentApprovalRecord,
    DocumentAuditLog,
    DocumentCategory,
    DocumentDepartmentTag,
    DocumentVersion,
)


class DocumentVersionInline(admin.TabularInline):
    model = DocumentVersion
    extra = 0
    fields = (
        "version_number",
        "file_name",
        "file_hash",
        "uploaded_by",
        "uploaded_at",
        "is_active_version",
    )
    readonly_fields = fields
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


class DocumentAccessRuleInline(admin.StackedInline):
    model = DocumentAccessRule
    extra = 0
    filter_horizontal = ("allowed_membership_types",)


class DocumentAuditLogInline(admin.TabularInline):
    model = DocumentAuditLog
    extra = 0
    fields = ("action", "actor", "timestamp", "ip_address", "metadata")
    readonly_fields = fields
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


class DocumentAccessLogInline(admin.TabularInline):
    model = DocumentAccessLog
    extra = 0
    fields = ("action", "user", "status", "timestamp", "ip_address")
    readonly_fields = fields
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(DocumentCategory)
class DocumentCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "description")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(DocumentDepartmentTag)
class DocumentDepartmentTagAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = (
        "document_number",
        "title",
        "category",
        "status",
        "requires_approval",
        "owner",
        "is_deleted",
        "created_at",
    )
    list_filter = (
        "status",
        "requires_approval",
        "is_deleted",
        "category",
        "created_at",
    )
    search_fields = ("document_number", "title", "description", "owner__email")
    filter_horizontal = ("department_tags",)
    raw_id_fields = ("owner", "current_version")
    readonly_fields = (
        "id",
        "document_number",
        "current_version",
        "created_at",
        "updated_at",
        "deleted_at",
    )
    inlines = (
        DocumentVersionInline,
        DocumentAccessRuleInline,
        DocumentAccessLogInline,
        DocumentAuditLogInline,
    )
    actions = ("soft_delete_selected",)

    @admin.action(description="Soft-delete selected documents")
    def soft_delete_selected(self, request, queryset):
        updated = 0
        for document in queryset:
            try:
                services.DocumentService.soft_delete_document(
                    document=document,
                    actor=request.user,
                )
            except (ValidationError, PermissionDenied) as exc:
                self.message_user(request, str(exc), messages.WARNING)
            else:
                updated += 1
        self.message_user(
            request,
            f"{updated} document(s) soft-deleted.",
            messages.SUCCESS,
        )


@admin.register(DocumentVersion)
class DocumentVersionAdmin(admin.ModelAdmin):
    list_display = (
        "document",
        "version_number",
        "file_name",
        "uploaded_by",
        "uploaded_at",
        "is_active_version",
    )
    list_filter = ("is_active_version", "uploaded_at")
    search_fields = ("document__document_number", "file_name", "file_hash")
    raw_id_fields = ("document", "uploaded_by")
    readonly_fields = (
        "id",
        "document",
        "version_number",
        "file",
        "file_name",
        "file_hash",
        "change_summary",
        "uploaded_by",
        "uploaded_at",
        "is_active_version",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(DocumentAccessLog)
class DocumentAccessLogAdmin(admin.ModelAdmin):
    list_display = ("document", "action", "status", "user", "timestamp")
    list_filter = ("action", "status", "timestamp")
    search_fields = ("document__document_number", "user__email", "ip_address")
    raw_id_fields = ("document", "user")
    readonly_fields = (
        "id",
        "document",
        "user",
        "action",
        "ip_address",
        "user_agent",
        "timestamp",
        "status",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(DocumentApprovalRecord)
class DocumentApprovalRecordAdmin(admin.ModelAdmin):
    list_display = ("document", "approval_request", "status", "approved_at")
    list_filter = ("status", "approved_at")
    search_fields = ("document__document_number",)
    raw_id_fields = ("document", "approval_request", "approved_by")
    readonly_fields = (
        "id",
        "document",
        "approval_request",
        "status",
        "approved_at",
        "approved_by",
    )


@admin.register(DocumentAuditLog)
class DocumentAuditLogAdmin(admin.ModelAdmin):
    list_display = ("document", "action", "actor", "timestamp", "ip_address")
    list_filter = ("action", "timestamp")
    search_fields = ("document__document_number", "actor__email", "metadata")
    raw_id_fields = ("document", "version", "actor")
    readonly_fields = (
        "id",
        "document",
        "version",
        "action",
        "actor",
        "timestamp",
        "ip_address",
        "user_agent",
        "metadata",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
