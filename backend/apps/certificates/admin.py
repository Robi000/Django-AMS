from __future__ import annotations

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError

from .models import (
    Certificate,
    CertificateAuditLog,
    CertificateRevocation,
    CertificateVerificationLog,
)
from .services import CertificateService


class CertificateVerificationLogInline(admin.TabularInline):
    model = CertificateVerificationLog
    extra = 0
    fields = (
        "accessed_at",
        "ip_address",
        "user_agent",
        "verification_result",
    )
    readonly_fields = fields
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


class CertificateAuditLogInline(admin.TabularInline):
    model = CertificateAuditLog
    extra = 0
    fields = ("action", "actor", "timestamp", "metadata")
    readonly_fields = fields
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = (
        "certificate_code",
        "full_name",
        "certificate_title",
        "status",
        "issued_date",
        "expiry_date",
        "issued_by",
    )
    list_filter = ("status", "issued_date", "expiry_date")
    search_fields = (
        "certificate_code",
        "full_name",
        "certificate_title",
        "issued_for",
        "user__email",
    )
    raw_id_fields = ("user", "member", "issued_by")
    readonly_fields = (
        "id",
        "certificate_code",
        "full_name",
        "issued_for",
        "issued_date",
        "qr_token",
        "qr_image",
        "created_at",
        "updated_at",
    )
    inlines = (CertificateAuditLogInline, CertificateVerificationLogInline)
    actions = ("revoke_selected",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description="Revoke selected certificates")
    def revoke_selected(self, request, queryset):
        updated = 0
        for certificate in queryset:
            try:
                CertificateService.revoke_certificate(
                    certificate=certificate,
                    revoked_by=request.user,
                    reason="Revoked from Django admin.",
                )
            except (ValidationError, PermissionDenied) as exc:
                self.message_user(request, str(exc), messages.WARNING)
            else:
                updated += 1
        self.message_user(
            request,
            f"{updated} certificate(s) revoked.",
            messages.SUCCESS,
        )


@admin.register(CertificateVerificationLog)
class CertificateVerificationLogAdmin(admin.ModelAdmin):
    list_display = (
        "certificate",
        "verification_result",
        "ip_address",
        "accessed_at",
    )
    list_filter = ("verification_result", "accessed_at")
    search_fields = (
        "certificate__certificate_code",
        "ip_address",
        "user_agent",
    )
    raw_id_fields = ("certificate",)
    readonly_fields = (
        "id",
        "certificate",
        "accessed_at",
        "ip_address",
        "user_agent",
        "verification_result",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CertificateRevocation)
class CertificateRevocationAdmin(admin.ModelAdmin):
    list_display = ("certificate", "revoked_by", "revoked_at")
    list_filter = ("revoked_at",)
    search_fields = (
        "certificate__certificate_code",
        "certificate__full_name",
        "reason",
    )
    raw_id_fields = ("certificate", "revoked_by")
    readonly_fields = (
        "id",
        "certificate",
        "revoked_by",
        "reason",
        "revoked_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CertificateAuditLog)
class CertificateAuditLogAdmin(admin.ModelAdmin):
    list_display = ("certificate", "action", "actor", "timestamp")
    list_filter = ("action", "timestamp")
    search_fields = (
        "certificate__certificate_code",
        "certificate__full_name",
        "actor__email",
    )
    raw_id_fields = ("certificate", "actor")
    readonly_fields = (
        "id",
        "certificate",
        "action",
        "actor",
        "timestamp",
        "metadata",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
