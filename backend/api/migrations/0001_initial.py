import uuid

import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="DatasetRecord",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=160)),
                ("source", models.CharField(default="CICIDS2017", max_length=80)),
                ("file_name", models.CharField(max_length=255)),
                ("sha256", models.CharField(blank=True, max_length=64)),
                ("row_count", models.PositiveBigIntegerField(blank=True, null=True)),
                ("feature_count", models.PositiveIntegerField(blank=True, null=True)),
                ("target_column", models.CharField(blank=True, max_length=128)),
                ("status", models.CharField(choices=[("pending", "Pending review"), ("validated", "Validated"), ("rejected", "Rejected")], default="pending", max_length=16)),
                ("notes", models.TextField(blank=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sentinel_datasets", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="DetectionRun",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("model_version", models.CharField(max_length=100)),
                ("status", models.CharField(choices=[("queued", "Queued"), ("running", "Running"), ("completed", "Completed"), ("failed", "Failed")], default="queued", max_length=16)),
                ("rows_processed", models.PositiveBigIntegerField(default=0)),
                ("summary", models.JSONField(blank=True, default=dict)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sentinel_runs", to=settings.AUTH_USER_MODEL)),
                ("dataset", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="runs", to="api.datasetrecord")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="Alert",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("record_reference", models.PositiveBigIntegerField()),
                ("predicted_label", models.CharField(max_length=100)),
                ("severity", models.CharField(choices=[("low", "Low"), ("medium", "Medium"), ("high", "High"), ("critical", "Critical")], max_length=12)),
                ("confidence", models.DecimalField(decimal_places=6, max_digits=7, validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(1)])),
                ("explanation", models.JSONField(blank=True, default=dict)),
                ("status", models.CharField(choices=[("new", "New"), ("investigating", "Investigating"), ("resolved", "Resolved"), ("false_positive", "False positive")], default="new", max_length=20)),
                ("detection_run", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="alerts", to="api.detectionrun")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="Investigation",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("status", models.CharField(choices=[("open", "Open"), ("investigating", "Investigating"), ("resolved", "Resolved")], default="open", max_length=16)),
                ("outcome", models.CharField(choices=[("pending", "Pending"), ("true_positive", "True positive"), ("false_positive", "False positive"), ("inconclusive", "Inconclusive")], default="pending", max_length=20)),
                ("notes", models.TextField(blank=True)),
                ("alert", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="investigation", to="api.alert")),
                ("assigned_to", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="sentinel_investigations", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.CreateModel(
            name="AuditEvent",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("action", models.CharField(choices=[("create", "Create"), ("update", "Update"), ("status_change", "Status change")], max_length=20)),
                ("entity_type", models.CharField(max_length=80)),
                ("entity_id", models.CharField(max_length=64)),
                ("summary", models.CharField(max_length=255)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="sentinel_audit_events", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="datasetrecord",
            index=models.Index(fields=["status", "created_at"], name="api_dataset_status_created_idx"),
        ),
        migrations.AddIndex(
            model_name="detectionrun",
            index=models.Index(fields=["status", "created_at"], name="api_detect_status_created_idx"),
        ),
        migrations.AddIndex(
            model_name="alert",
            index=models.Index(fields=["status", "severity", "created_at"], name="api_alert_status_severity_idx"),
        ),
        migrations.AddConstraint(
            model_name="alert",
            constraint=models.UniqueConstraint(fields=("detection_run", "record_reference"), name="unique_alert_per_run_record"),
        ),
        migrations.AddIndex(
            model_name="auditevent",
            index=models.Index(fields=["entity_type", "entity_id", "created_at"], name="api_audit_entity_created_idx"),
        ),
    ]
