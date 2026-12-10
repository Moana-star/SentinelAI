from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0013_case_outcome_timeline"),
    ]

    operations = [
        migrations.AddField(
            model_name="datasetrecord",
            name="project",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="datasets", to="api.researchproject",
            ),
        ),
        migrations.AddField(
            model_name="securitycase",
            name="project",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="cases", to="api.researchproject",
            ),
        ),
    ]
