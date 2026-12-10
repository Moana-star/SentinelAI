from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0012_workspaces_threat_intelligence"),
    ]

    operations = [
        migrations.AlterField(
            model_name="caseevent",
            name="event_type",
            field=models.CharField(
                choices=[
                    ("created", "Case opened"),
                    ("note", "Analyst note"),
                    ("status_changed", "Status changed"),
                    ("assignment_changed", "Assignment changed"),
                    ("outcome_changed", "Outcome changed"),
                    ("resolution_updated", "Resolution updated"),
                    ("evidence_added", "Evidence added"),
                ],
                default="note",
                max_length=24,
            ),
        ),
    ]
