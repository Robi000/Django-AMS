import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.core.files import File
from django.db import transaction
from django.utils import timezone
from dateutil.relativedelta import relativedelta

from apps.accounts.models import User, UserProfile
from apps.members.models import (
    Member,
    MemberDocument,
    MembershipApplication,
    MembershipType,
    PaymentStatus,
)
from apps.members import services


PASSWORD = "Test@12345"
PDF_PATH = os.path.join(os.path.dirname(__file__), "a.pdf")


membership_type = MembershipType.objects.filter(is_active=True).last()

if not membership_type:
    raise Exception("No active MembershipType found. Create one first.")

if not os.path.exists(PDF_PATH):
    raise Exception(f"a.pdf not found here: {PDF_PATH}")


users_created = 0
applications_created = 0
documents_created = 0
members_created = 0


with transaction.atomic():
    for i in range(151, 201):
        email = f"user{i}@example.com"

        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                "is_active": True,
                "email_verified": True,
            },
        )

        if created:
            user.set_password(PASSWORD)
            user.save()
            users_created += 1

        UserProfile.objects.get_or_create(
            user=user,
            defaults={
                "first_name": f"User{i}",
                "last_name": "Test",
                "phone_number": f"+251900{i:06d}",
                "professional_title": "Environmental Expert",
            },
        )

        # Users 151-160: create 10 membership applications + attach a.pdf
        if 151 <= i <= 160:
            application, app_created = (
                MembershipApplication.objects.get_or_create(
                    applicant=user,
                    membership_type=membership_type,
                    defaults={
                        "professional_background": (
                            f"Professional background for user {i}"
                        ),
                    },
                )
            )

            if app_created:
                applications_created += 1

            with open(PDF_PATH, "rb") as pdf:
                document = MemberDocument.objects.create(
                    application=application,
                    document_type="Supporting Document",
                    created_by=user,
                    updated_by=user,
                )
                document.file.save(f"user{i}_a.pdf", File(pdf), save=True)
                documents_created += 1

        # Users 161-200: create 40 members directly
        if 161 <= i <= 200:
            join_date = timezone.now().date()
            expiry_date = join_date + relativedelta(
                months=membership_type.validity_period_months
            )

            member, member_created = Member.objects.get_or_create(
                user=user,
                defaults={
                    "membership_type": membership_type,
                    "join_date": join_date,
                    "expiry_date": expiry_date,
                    "payment_status": PaymentStatus.PAID,
                },
            )

            if member_created:
                members_created += 1


print("=" * 50)
print(f"Users created: {users_created}")
print(f"Applications created: {applications_created}")
print(f"Documents attached: {documents_created}")
print(f"Members created: {members_created}")
print(f"Password for all users: {PASSWORD}")
print("=" * 50)