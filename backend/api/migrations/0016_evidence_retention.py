import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0015_evidence_malware_scan"),
    ]

    operations = [
        migrations.AlterField(
            model_name="evidenceattachment",
            name="file",
            field=models.FileField(blank=True, max_length=512, upload_to="sentinelai/evidence/%Y/%m/"),
        ),
        migrations.AddField(
            model_name="evidenceattachment",
            name="retention_until",
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="evidenceattachment",
            name="legal_hold",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="evidenceattachment",
            name="purged_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
