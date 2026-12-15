import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("api", "0009_workerheartbeat"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="LiveThreatFinding", fields=[
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("rule_id", models.CharField(max_length=100)),
            ("title", models.CharField(max_length=200)),
            ("severity", models.CharField(choices=[("low","Low"),("medium","Medium"),("high","High"),("critical","Critical")], max_length=12)),
            ("status", models.CharField(choices=[("new","New"),("investigating","Investigating"),("resolved","Resolved"),("false_positive","False positive")], default="new", max_length=20)),
            ("explanation", models.JSONField(blank=True, default=dict)),
            ("event", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="finding", to="api.livetelemetryevent")),
            ("sensor", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="findings", to="api.networksensor")),
        ], options={"ordering":["-created_at"]}),
        migrations.AddIndex(model_name="livethreatfinding", index=models.Index(fields=["status","severity","created_at"], name="api_livefind_status_2f21a1_idx")),
        migrations.CreateModel(name="LiveThreatInvestigation", fields=[
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("outcome", models.CharField(choices=[("pending","Pending"),("true_positive","True positive"),("false_positive","False positive"),("inconclusive","Inconclusive")], default="pending", max_length=20)),
            ("notes", models.TextField(blank=True)),
            ("evidence", models.JSONField(blank=True, default=list)),
            ("assigned_to", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ("finding", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="investigation", to="api.livethreatfinding")),
        ]),
    ]
