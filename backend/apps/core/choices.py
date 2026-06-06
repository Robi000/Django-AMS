from django.db import models


class MembershipStatus(models.TextChoices):
    """Lifecycle states for association membership records."""

    APPLIED = "applied", "Applied"
    UNDER_REVIEW = "under_review", "Under Review"
    APPROVED = "approved", "Approved"
    ACTIVE = "active", "Active"
    SUSPENDED = "suspended", "Suspended"
    EXPIRED = "expired", "Expired"
    REJECTED = "rejected", "Rejected"


class ApprovalStatus(models.TextChoices):
    """Reusable governance and workflow approval states."""

    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    ABSTAINED = "abstained", "Abstained"
    RESOLVED = "resolved", "Resolved"


class FinanceStatus(models.TextChoices):
    """Reusable states for controlled financial records."""

    DRAFT = "draft", "Draft"
    PENDING_APPROVAL = "pending_approval", "Pending Approval"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    FINALIZED = "finalized", "Finalized"


class PublicationStatus(models.TextChoices):
    """Editorial lifecycle states for publishable content."""

    DRAFT = "draft", "Draft"
    SUBMITTED = "submitted", "Submitted"
    UNDER_REVIEW = "under_review", "Under Review"
    PUBLISHED = "published", "Published"
    REJECTED = "rejected", "Rejected"
    ARCHIVED = "archived", "Archived"


class DocumentStatus(models.TextChoices):
    """Generic document lifecycle states."""

    DRAFT = "draft", "Draft"
    REVIEW = "review", "Review"
    APPROVED = "approved", "Approved"
    ARCHIVED = "archived", "Archived"
