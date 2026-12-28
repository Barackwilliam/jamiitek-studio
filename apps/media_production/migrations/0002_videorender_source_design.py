from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("media_production", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="videorender",
            name="source",
            field=models.CharField(default="server", max_length=20),
        ),
        migrations.AddField(
            model_name="videorender",
            name="design",
            field=models.JSONField(blank=True, null=True),
        ),
    ]
