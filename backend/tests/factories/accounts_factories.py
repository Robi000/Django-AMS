from __future__ import annotations

import factory
from django.utils import timezone

from apps.accounts.models import CommitteeProfile, User, UserProfile


class UserFactory(factory.django.DjangoModelFactory):
    """Valid active user with a hashed password."""

    class Meta:
        model = User
        django_get_or_create = ("email",)

    email = factory.Sequence(lambda n: f"user{n}@example.com")
    is_active = True
    email_verified = True

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        password = kwargs.pop("password", "StrongerPass123!")
        return model_class.objects.create_user(password=password, **kwargs)


class UserProfileFactory(factory.django.DjangoModelFactory):
    """Human profile for identity snapshot tests."""

    class Meta:
        model = UserProfile

    user = factory.SubFactory(UserFactory)
    first_name = factory.Sequence(lambda n: f"First{n}")
    last_name = factory.Sequence(lambda n: f"Last{n}")
    professional_title = "Environmental Specialist"


class CommitteeUserFactory(UserFactory):
    """User with an active fixed committee profile."""

    class Meta:
        model = User
        skip_postgeneration_save = True

    class Params:
        position = CommitteeProfile.Position.SECRETARY

    is_committee_member = True

    @factory.post_generation
    def committee_profile(self, create, extracted, **kwargs):
        if not create:
            return
        position = kwargs.pop(
            "position",
            extracted or CommitteeProfile.Position.SECRETARY,
        )
        CommitteeProfile.objects.create(
            user=self,
            position=position,
            is_active=True,
            appointed_at=timezone.now(),
        )
        self.refresh_from_db()


class SuperUserFactory(UserFactory):
    """Staff superuser for emergency-governance tests."""

    class Meta:
        model = User

    is_staff = True
    is_superuser = True
