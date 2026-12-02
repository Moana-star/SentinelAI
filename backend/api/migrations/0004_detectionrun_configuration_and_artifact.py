from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0003_dataset_research_approval_status"),
    ]

    operations = [
        migrations.AddField(
            model_name="detectionrun",
            name="configuration",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name="detectionrun",
            name="artifact_file",
            field=models.FileField(blank=True, upload_to="sentinelai/models/%Y/%m/"),
        ),
    ]
