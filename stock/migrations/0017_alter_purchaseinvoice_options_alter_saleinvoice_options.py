from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("stock", "0016_purchaseinvoice_void_reason_purchaseinvoice_voided_and_more"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="purchaseinvoice",
            options={"ordering": ["-date", "-created_at"]},
        ),
        migrations.AlterModelOptions(
            name="saleinvoice",
            options={"ordering": ["-date", "-created_at"]},
        ),
    ]
