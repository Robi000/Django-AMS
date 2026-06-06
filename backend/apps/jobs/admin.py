from __future__ import annotations

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError

from . import services
from .models import JobApplicationClick, JobCategory, JobLocation, JobPost


class JobApplicationClickInline(admin.TabularInline):
    model = JobApplicationClick
    extra = 0
    fields = ("member", "ip_address", "user_agent", "clicked_at")
    readonly_fields = fields
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(JobCategory)
class JobCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(JobLocation)
class JobLocationAdmin(admin.ModelAdmin):
    list_display = ("country", "region", "city", "remote_allowed")
    list_filter = ("country", "remote_allowed")
    search_fields = ("country", "region", "city")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(JobPost)
class JobPostAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "organization_name",
        "status",
        "visibility",
        "deadline",
        "published_at",
        "total_clicks",
    )
    list_filter = (
        "status",
        "visibility",
        "employment_type",
        "experience_level",
        "category",
        "deadline",
        "published_at",
    )
    search_fields = (
        "title",
        "organization_name",
        "description",
        "category__name",
    )
    raw_id_fields = (
        "category",
        "location",
        "created_by",
        "updated_by",
        "published_by",
    )
    readonly_fields = (
        "id",
        "public_id",
        "slug",
        "published_at",
        "closed_at",
        "archived_at",
        "total_clicks",
        "created_at",
        "updated_at",
    )
    inlines = (JobApplicationClickInline,)
    actions = ("publish_selected", "close_selected", "archive_selected")

    @admin.action(description="Publish selected jobs")
    def publish_selected(self, request, queryset):
        self._apply_action(request, queryset, services.publish_job_post)

    @admin.action(description="Close selected jobs")
    def close_selected(self, request, queryset):
        self._apply_action(request, queryset, services.close_job_post)

    @admin.action(description="Archive selected jobs")
    def archive_selected(self, request, queryset):
        self._apply_action(request, queryset, services.archive_job_post)

    def _apply_action(self, request, queryset, service):
        updated = 0
        for job in queryset:
            try:
                service(job=job, actor=request.user)
            except (ValidationError, PermissionDenied) as exc:
                self.message_user(request, str(exc), messages.WARNING)
            else:
                updated += 1
        self.message_user(
            request, f"{updated} job(s) updated.", messages.SUCCESS
        )


@admin.register(JobApplicationClick)
class JobApplicationClickAdmin(admin.ModelAdmin):
    list_display = ("job_post", "member", "ip_address", "clicked_at")
    list_filter = ("clicked_at",)
    search_fields = (
        "job_post__title",
        "member__member_number",
        "ip_address",
        "user_agent",
    )
    raw_id_fields = ("job_post", "member")
    readonly_fields = (
        "id",
        "job_post",
        "member",
        "ip_address",
        "user_agent",
        "clicked_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
