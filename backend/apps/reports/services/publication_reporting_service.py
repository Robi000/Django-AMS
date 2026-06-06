from __future__ import annotations

from datetime import date

from django.db.models import Count
from django.db.models.functions import TruncMonth

from apps.core.choices import ApprovalStatus
from apps.publications.models import (
    Publication,
    PublicationReaction,
    PublicationStatus,
)


class PublicationReportingService:
    """Governance and engagement analytics for publications."""

    @staticmethod
    def get_publication_totals(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        queryset = _publications(start_date=start_date, end_date=end_date)
        return {
            "total_publications": queryset.count(),
            "submitted": queryset.filter(
                status=PublicationStatus.SUBMITTED,
            ).count(),
            "approved": queryset.filter(
                approval_status=ApprovalStatus.APPROVED,
            ).count(),
            "rejected": queryset.filter(
                status=PublicationStatus.REJECTED,
            ).count(),
            "published": queryset.filter(
                status=PublicationStatus.PUBLISHED,
            ).count(),
            "archived": queryset.filter(
                status=PublicationStatus.ARCHIVED,
            ).count(),
        }

    @staticmethod
    def get_reaction_analytics(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        reactions = PublicationReaction.objects.select_related(
            "publication",
            "member",
        )
        if start_date:
            reactions = reactions.filter(created_at__date__gte=start_date)
        if end_date:
            reactions = reactions.filter(created_at__date__lte=end_date)
        return {
            "total_reactions": reactions.count(),
            "by_type": list(
                reactions.values("reaction_type")
                .annotate(total=Count("id"))
                .order_by("reaction_type")
            ),
            "top_publications": PublicationReportingService.top_reacted(),
        }

    @staticmethod
    def top_reacted(limit: int = 10) -> list[dict]:
        queryset = (
            Publication.objects.select_related("category")
            .annotate(reaction_count=Count("reactions"))
            .filter(reaction_count__gt=0)
            .order_by("-reaction_count", "title")[:limit]
        )
        return [
            {
                "id": str(publication.id),
                "title": publication.title,
                "status": publication.status,
                "category": (
                    publication.category.name if publication.category else ""
                ),
                "reaction_count": publication.reaction_count,
            }
            for publication in queryset
        ]

    @staticmethod
    def get_category_popularity() -> list[dict]:
        return list(
            Publication.objects.values("category__name")
            .annotate(
                publications=Count("id"),
                reactions=Count("reactions"),
            )
            .order_by("-publications", "category__name")
        )

    @staticmethod
    def get_submission_trends(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        queryset = _publications(start_date=start_date, end_date=end_date)
        return list(
            queryset.annotate(month=TruncMonth("submitted_at"))
            .exclude(submitted_at__isnull=True)
            .values("month")
            .annotate(total=Count("id"))
            .order_by("month")
        )

    @staticmethod
    def get_approval_success_rates(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        queryset = _publications(start_date=start_date, end_date=end_date)
        reviewed = queryset.filter(
            approval_status__in=[
                ApprovalStatus.APPROVED,
                ApprovalStatus.REJECTED,
            ]
        )
        approved = reviewed.filter(
            approval_status=ApprovalStatus.APPROVED,
        ).count()
        total = reviewed.count()
        return {
            "reviewed": total,
            "approved": approved,
            "rejected": reviewed.filter(
                approval_status=ApprovalStatus.REJECTED,
            ).count(),
            "approval_rate": _rate(approved, total),
        }

    @staticmethod
    def get_summary(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict:
        return {
            "totals": PublicationReportingService.get_publication_totals(
                start_date=start_date,
                end_date=end_date,
            ),
            "engagement": (
                PublicationReportingService.get_reaction_analytics(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "category_popularity": (
                PublicationReportingService.get_category_popularity()
            ),
            "submission_trends": (
                PublicationReportingService.get_submission_trends(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
            "approval_success": (
                PublicationReportingService.get_approval_success_rates(
                    start_date=start_date,
                    end_date=end_date,
                )
            ),
        }


def _publications(
    *,
    start_date: date | None = None,
    end_date: date | None = None,
):
    queryset = Publication.objects.select_related(
        "category",
        "author_user",
        "author_member",
    ).prefetch_related("tags")
    if start_date:
        queryset = queryset.filter(created_at__date__gte=start_date)
    if end_date:
        queryset = queryset.filter(created_at__date__lte=end_date)
    return queryset


def _rate(count: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round((count / total) * 100, 2)
