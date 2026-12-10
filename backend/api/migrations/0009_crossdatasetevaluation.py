# Generated for queued cross-dataset research evaluations.
import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0008_investigationevent"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CrossDatasetEvaluation",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("model_version", models.CharField(default="sentinelai-baseline-v1", max_length=100)),
                ("configuration", models.JSONField(default=dict)),
                ("summary", models.JSONField(blank=True, default=dict)),
                ("artifact_file", models.FileField(blank=True, upload_to="sentinelai/cross-evaluations/%Y/%m/")),
                ("status", models.CharField(choices=[("queued", "Queued"), ("running", "Running"), ("completed", "Completed"), ("failed", "Failed")], default="queued", max_length=16)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sentinel_cross_dataset_evaluations", to=settings.AUTH_USER_MODEL)),
                ("source_dataset", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="source_evaluations", to="api.datasetrecord")),
                ("target_dataset", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="target_evaluations", to="api.datasetrecord")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="crossdatasetevaluation",
            index=models.Index(fields=["status", "created_at"], name="api_cross_eval_status_created_idx"),
        ),
    ]
