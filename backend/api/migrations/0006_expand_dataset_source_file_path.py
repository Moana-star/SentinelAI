"""Allow account-scoped private Blob paths longer than Django FileField defaults."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0005_rename_api_alert_status_severity_idx_api_alert_status_c805fa_idx_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="datasetrecord",
            name="source_file",
            field=models.FileField(
                blank=True,
                max_length=512,
                upload_to="sentinelai/datasets/%Y/%m/",
            ),
        ),
    ]
