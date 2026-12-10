# Generated for the append-only investigation timeline.
import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0007_mpesa_payment_subscription"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="InvestigationEvent",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("event_type", models.CharField(choices=[("note", "Analyst note"), ("created", "Investigation opened"), ("status_changed", "Status changed"), ("assignment_changed", "Assignment changed")], default="note", max_length=24)),
                ("message", models.TextField(max_length=5000)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="sentinel_investigation_events", to=settings.AUTH_USER_MODEL)),
                ("investigation", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="timeline_events", to="api.investigation")),
            ],
            options={"ordering": ["created_at", "id"]},
        ),
        migrations.AddIndex(
            model_name="investigationevent",
            index=models.Index(fields=["investigation", "created_at"], name="api_inv_event_inv_created_idx"),
        ),
    ]
