from __future__ import annotations

from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from apps.reports.services.export_service import ExportService


class DateRangeQuerySerializer(serializers.Serializer):
    """Common optional date-range query parameters."""

    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)

    def validate(self, attrs):
        start_date = attrs.get("start_date")
        end_date = attrs.get("end_date")
        if start_date and end_date and start_date > end_date:
            raise serializers.ValidationError(
                "start_date cannot be after end_date."
            )
        return attrs


class ExpiringMembershipQuerySerializer(serializers.Serializer):
    """Query serializer for expiring membership reports."""

    days = serializers.IntegerField(min_value=1, max_value=365, default=30)


class FinanceReportQuerySerializer(DateRangeQuerySerializer):
    """Finance report filters."""

    year = serializers.IntegerField(required=False, min_value=2000)
    month = serializers.IntegerField(required=False, min_value=1, max_value=12)


class ExportQuerySerializer(DateRangeQuerySerializer):
    """CSV export query validation."""

    export_type = serializers.ChoiceField(
        choices=sorted(ExportService.EXPORT_TYPES),
    )


class CacheRefreshSerializer(serializers.Serializer):
    """Manual dashboard-cache refresh request."""

    namespace = serializers.CharField(required=False, allow_blank=True)


def month_bounds(year: int | None, month: int | None):
    """Return a date range for a month or a broad default range."""
    if not year and not month:
        return None, None
    today = timezone.localdate()
    year = year or today.year
    month = month or today.month
    start = today.replace(year=year, month=month, day=1)
    if month == 12:
        end = start.replace(year=year + 1, month=1, day=1)
    else:
        end = start.replace(month=month + 1, day=1)
    return start, end - timedelta(days=1)
