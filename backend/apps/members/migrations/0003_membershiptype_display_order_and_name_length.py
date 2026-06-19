from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("members", "0002_dynamic_membership_types"),
    ]

    operations = [
        migrations.AddField(
            model_name="membershiptype",
            name="display_order",
            field=models.PositiveIntegerField(db_index=True, default=0),
        ),
        migrations.AlterField(
            model_name="membershiptype",
            name="name",
            field=models.CharField(db_index=True, max_length=255, unique=True),
        ),
        migrations.AlterModelOptions(
            name="membershiptype",
            options={"ordering": ["display_order", "name"]},
        ),
    ]
