from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0016_evidence_retention"),
    ]

    operations = [
        migrations.AddField(
            model_name="evidenceattachment",
            name="scan_status",
            field=models.CharField(
                choices=[
                    ("pending", "Awaiting malware scan"),
                    ("clean", "Scan passed"),
                    ("infected", "Malware detected"),
                    ("error", "Scan unavailable or failed"),
                ],
                default="pending",
                max_length=12,
            ),
        ),
        migrations.AddField(
            model_name="evidenceattachment",
            name="scan_engine",
            field=models.CharField(blank=True, max_length=80),
        ),
        migrations.AddField(
            model_name="evidenceattachment",
            name="scan_detail",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="evidenceattachment",
            name="scanned_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
