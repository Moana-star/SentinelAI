from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0002_datasetrecord_source_file_and_validation_report"),
    ]

    operations = [
        migrations.AlterField(
            model_name="datasetrecord",
            name="status",
            field=models.CharField(
                choices=[
                    ("pending", "Pending review"),
                    ("validated", "Basic checks passed"),
                    ("approved", "Research review approved"),
                    ("rejected", "Rejected"),
                ],
                default="pending",
                max_length=16,
            ),
        ),
    ]
