from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="datasetrecord",
            name="source_file",
            field=models.FileField(blank=True, upload_to="sentinelai/datasets/%Y/%m/"),
        ),
        migrations.AddField(
            model_name="datasetrecord",
            name="validation_report",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
