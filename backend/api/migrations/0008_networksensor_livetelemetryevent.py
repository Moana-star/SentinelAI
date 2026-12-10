# Generated for SentinelAI live telemetry ingestion.
import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0007_mpesa_payment_subscription"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="NetworkSensor",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=120)),
                ("token_sha256", models.CharField(max_length=64, unique=True)),
                ("active", models.BooleanField(default=True)),
                ("last_seen_at", models.DateTimeField(blank=True, null=True)),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sentinel_network_sensors", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="LiveTelemetryEvent",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("event_id", models.CharField(max_length=128)),
                ("observed_at", models.DateTimeField()),
                ("event_type", models.CharField(default="network_flow", max_length=40)),
                ("source_ip", models.GenericIPAddressField(blank=True, null=True)),
                ("destination_ip", models.GenericIPAddressField(blank=True, null=True)),
                ("source_port", models.PositiveIntegerField(blank=True, null=True)),
                ("destination_port", models.PositiveIntegerField(blank=True, null=True)),
                ("protocol", models.CharField(blank=True, max_length=24)),
                ("payload", models.JSONField(blank=True, default=dict)),
                ("received_at", models.DateTimeField(auto_now_add=True)),
                ("sensor", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="events", to="api.networksensor")),
            ],
            options={"ordering": ["-observed_at"]},
        ),
        migrations.AddIndex(
            model_name="networksensor",
            index=models.Index(fields=["owner", "active"], name="api_network_owner_a3e4c1_idx"),
        ),
        migrations.AddConstraint(
            model_name="livetelemetryevent",
            constraint=models.UniqueConstraint(fields=("sensor", "event_id"), name="unique_live_event_per_sensor"),
        ),
        migrations.AddIndex(
            model_name="livetelemetryevent",
            index=models.Index(fields=["sensor", "observed_at"], name="api_live_sensor_4d8b7a_idx"),
        ),
        migrations.AddIndex(
            model_name="livetelemetryevent",
            index=models.Index(fields=["destination_ip", "observed_at"], name="api_live_destip_2a7c91_idx"),
        ),
    ]
