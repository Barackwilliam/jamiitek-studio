import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("creative_assets", "0002_alter_poster_format"),
    ]

    operations = [
        migrations.AddField(
            model_name="poster",
            name="layout",
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.AddField(
            model_name="poster",
            name="design",
            field=models.JSONField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="poster",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
    ]
