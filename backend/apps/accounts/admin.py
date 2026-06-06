from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import (
    AccessLog,
    CommitteeProfile,
    User,
    UserDocument,
    UserProfile,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for the email-only custom user."""

    ordering = ("email",)
    list_display = (
        "email",
        "is_staff",
        "is_active",
        "email_verified",
        "is_committee_member",
        "created_at",
    )
    list_filter = (
        "is_staff",
        "is_active",
        "email_verified",
        "is_committee_member",
        "is_mfa_enabled",
        "groups",
    )
    search_fields = ("email", "profile__first_name", "profile__last_name")
    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "last_login",
        "last_login_ip",
        "security_stamp",
    )
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            _("Security"),
            {
                "fields": (
                    "is_active",
                    "email_verified",
                    "is_mfa_enabled",
                    "last_login",
                    "last_login_ip",
                    "security_stamp",
                )
            },
        ),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_staff",
                    "is_superuser",
                    "is_committee_member",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (_("Important dates"), {"fields": ("created_at", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "password1",
                    "password2",
                    "is_staff",
                    "is_active",
                    "is_committee_member",
                ),
            },
        ),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Admin configuration for identity profile data."""

    list_display = (
        "user",
        "first_name",
        "last_name",
        "phone_number",
        "professional_title",
        "created_at",
    )
    search_fields = (
        "user__email",
        "first_name",
        "last_name",
        "phone_number",
        "professional_title",
    )
    raw_id_fields = ("user", "created_by", "updated_by")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(CommitteeProfile)
class CommitteeProfileAdmin(admin.ModelAdmin):
    """Admin configuration for fixed governance positions."""

    list_display = ("user", "position", "is_active", "appointed_at")
    list_filter = ("position", "is_active")
    search_fields = ("user__email", "user__profile__first_name")
    raw_id_fields = ("user", "created_by", "updated_by")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(AccessLog)
class AccessLogAdmin(admin.ModelAdmin):
    """Read-only admin for security audit events."""

    list_display = ("user", "action", "ip_address", "timestamp")
    list_filter = ("action", "timestamp")
    search_fields = ("user__email", "ip_address", "user_agent")
    readonly_fields = (
        "id",
        "user",
        "action",
        "ip_address",
        "user_agent",
        "timestamp",
        "metadata",
    )
    date_hierarchy = "timestamp"

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(UserDocument)
class UserDocumentAdmin(admin.ModelAdmin):
    """Admin configuration for private identity documents."""

    list_display = (
        "document_number",
        "user",
        "document_type",
        "status",
        "is_verified",
        "uploaded_at",
        "uploaded_by",
    )
    list_filter = ("document_type", "status", "is_verified", "uploaded_at")
    search_fields = ("document_number", "user__email", "document_type")
    raw_id_fields = ("user", "uploaded_by", "created_by", "updated_by")
    readonly_fields = (
        "id",
        "document_number",
        "uploaded_at",
        "created_at",
        "updated_at",
    )
