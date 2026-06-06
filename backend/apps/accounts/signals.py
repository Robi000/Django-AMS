from __future__ import annotations

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import CommitteeProfile, User, UserProfile


@receiver(post_save, sender=User)
def create_user_profile(
    sender: type[User],
    instance: User,
    created: bool,
    **kwargs: object,
) -> None:
    """Create exactly one profile row for every new user."""
    if created:
        UserProfile.objects.get_or_create(user=instance)


@receiver(pre_save, sender=CommitteeProfile)
def enforce_committee_position_uniqueness(
    sender: type[CommitteeProfile],
    instance: CommitteeProfile,
    **kwargs: object,
) -> None:
    """Deactivate previous active holder before saving a new active holder."""
    instance.deactivate_conflicting_profiles()


@receiver(post_save, sender=CommitteeProfile)
def sync_user_committee_flag(
    sender: type[CommitteeProfile],
    instance: CommitteeProfile,
    **kwargs: object,
) -> None:
    """Keep the denormalized user committee flag consistent."""
    has_active_profile = CommitteeProfile.objects.filter(
        user=instance.user,
        is_active=True,
    ).exists()

    if instance.user.is_committee_member != has_active_profile:
        User.objects.filter(pk=instance.user_id).update(
            is_committee_member=has_active_profile
        )


@receiver(post_save, sender=User)
def deactivate_governance_for_inactive_user(
    sender: type[User],
    instance: User,
    **kwargs: object,
) -> None:
    """Remove active committee authority when a user is deactivated."""
    if instance.is_active:
        return

    CommitteeProfile.objects.filter(user=instance, is_active=True).update(
        is_active=False
    )
    User.objects.filter(pk=instance.pk).update(is_committee_member=False)
