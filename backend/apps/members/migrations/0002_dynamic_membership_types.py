from decimal import Decimal

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def migrate_existing_membership_types(apps, schema_editor):
    MembershipType = apps.get_model("members", "MembershipType")
    name_map = {
        "student": "Student",
        "regular": "Regular",
        "honorary": "Honorary",
    }

    for membership_type in MembershipType._base_manager.all():
        normalized_name = str(membership_type.name).strip()
        lower_name = normalized_name.lower()

        if Decimal(membership_type.fee_amount or 0) == Decimal("0.00"):
            membership_type.requires_payment = False
            membership_type.fee_amount = Decimal("0.00")

        membership_type.name = name_map.get(lower_name, normalized_name)

        membership_type.save(
            update_fields=[
                "name",
                "requires_payment",
                "fee_amount",
                "updated_at",
            ]
        )


def reverse_existing_membership_types(apps, schema_editor):
    MembershipType = apps.get_model("members", "MembershipType")
    name_map = {
        "Student": "student",
        "Regular": "regular",
        "Honorary": "honorary",
    }

    for membership_type in MembershipType._base_manager.all():
        if membership_type.name in name_map:
            membership_type.name = name_map[membership_type.name]
            membership_type.save(update_fields=["name", "updated_at"])


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("members", "0001_initial"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="membershiptype",
            name="members_honorary_fee_zero",
        ),
        migrations.AddField(
            model_name="membershiptype",
            name="created_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="created_%(app_label)s_%(class)s_set",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="membershiptype",
            name="description",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="membershiptype",
            name="requires_payment",
            field=models.BooleanField(db_index=True, default=True),
        ),
        migrations.AddField(
            model_name="membershiptype",
            name="updated_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="updated_%(app_label)s_%(class)s_set",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AlterField(
            model_name="membershiptype",
            name="name",
            field=models.CharField(db_index=True, max_length=100, unique=True),
        ),
        migrations.RunPython(
            migrate_existing_membership_types,
            reverse_existing_membership_types,
        ),
    ]
