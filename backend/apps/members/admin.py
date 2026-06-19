from django.contrib import admin

from .models import (
    Member,
    MemberDocument,
    MembershipApplication,
    MembershipRenewal,
    MembershipStatusHistory,
    MembershipType,
)


class MemberDocumentInline(admin.TabularInline):
    model = MemberDocument
    extra = 0
    fields = ("document_type", "file", "verified_status", "created_at")
    readonly_fields = ("created_at",)
    show_change_link = True


@admin.register(MembershipType)
class MembershipTypeAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "fee_amount",
        "validity_period_months",
        "requires_payment",
        "display_order",
        "is_active",
        "is_deleted",
    )
    list_filter = ("requires_payment", "is_active", "is_deleted")
    search_fields = ("name", "description")
    ordering = ("display_order", "name")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(MembershipApplication)
class MembershipApplicationAdmin(admin.ModelAdmin):
    list_display = ("applicant", "membership_type", "status", "submitted_at")
    list_filter = ("membership_type", "status", "submitted_at")
    search_fields = ("applicant__email", "professional_background")
    inlines = (MemberDocumentInline,)
    raw_id_fields = (
        "applicant",
        "membership_type",
        "created_by",
        "updated_by",
    )
    readonly_fields = ("id", "submitted_at", "created_at", "updated_at")


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = (
        "member_number",
        "user",
        "membership_type",
        "status",
        "expiry_date",
        "payment_status",
    )
    list_filter = ("membership_type", "status", "payment_status")
    search_fields = (
        "member_number",
        "user__email",
        "user__profile__first_name",
        "user__profile__last_name",
    )
    raw_id_fields = ("user", "membership_type", "created_by", "updated_by")
    readonly_fields = (
        "id",
        "member_number",
        "join_date",
        "created_at",
        "updated_at",
    )
    inlines = (MemberDocumentInline,)


@admin.register(MemberDocument)
class MemberDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "document_type",
        "member",
        "application",
        "verified_status",
    )
    list_filter = ("document_type", "verified_status")
    search_fields = ("member__member_number", "application__applicant__email")
    raw_id_fields = ("member", "application", "created_by", "updated_by")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(MembershipStatusHistory)
class MembershipStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("member", "previous_status", "new_status", "timestamp")
    list_filter = ("new_status", "timestamp")
    search_fields = ("member__member_number", "reason")
    raw_id_fields = ("member", "changed_by")
    readonly_fields = (
        "id",
        "member",
        "previous_status",
        "new_status",
        "changed_by",
        "timestamp",
        "reason",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MembershipRenewal)
class MembershipRenewalAdmin(admin.ModelAdmin):
    list_display = (
        "member",
        "renewal_period",
        "period_start",
        "period_end",
        "amount_due",
        "payment_status",
        "renewal_status",
    )
    list_filter = ("payment_status", "renewal_status")
    search_fields = ("member__member_number", "renewal_period")
    raw_id_fields = ("member", "created_by", "updated_by")
    readonly_fields = ("id", "created_at", "updated_at")
