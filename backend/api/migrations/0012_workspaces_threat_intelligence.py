import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0011_usernotification"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="InstitutionWorkspace",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=180)),
                ("slug", models.SlugField(max_length=200, unique=True)),
                ("description", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="owned_institution_workspaces", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="WorkspaceMembership",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("role", models.CharField(choices=[("owner", "Owner"), ("admin", "Workspace administrator"), ("analyst", "Security analyst"), ("researcher", "Researcher"), ("viewer", "Read-only viewer")], default="viewer", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="institution_memberships", to=settings.AUTH_USER_MODEL)),
                ("workspace", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="memberships", to="api.institutionworkspace")),
            ],
        ),
        migrations.CreateModel(
            name="ResearchProject",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=180)),
                ("slug", models.SlugField(max_length=200)),
                ("description", models.TextField(blank=True)),
                ("status", models.CharField(choices=[("active", "Active"), ("paused", "Paused"), ("completed", "Completed"), ("archived", "Archived")], default="active", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sentinel_research_projects", to=settings.AUTH_USER_MODEL)),
                ("workspace", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="projects", to="api.institutionworkspace")),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.CreateModel(
            name="ProjectMembership",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("role", models.CharField(choices=[("manager", "Project manager"), ("analyst", "Analyst"), ("researcher", "Researcher"), ("viewer", "Read-only viewer")], default="viewer", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="memberships", to="api.researchproject")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="sentinel_project_roles", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="ThreatIntelligenceRecord",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("indicator_type", models.CharField(choices=[("ipv4", "IPv4 address"), ("domain", "Domain"), ("url", "URL"), ("file_hash", "File hash")], max_length=16)),
                ("indicator", models.CharField(max_length=2048)),
                ("provider", models.CharField(max_length=40)),
                ("source_url", models.URLField(blank=True, max_length=2048)),
                ("retrieved_at", models.DateTimeField()),
                ("expires_at", models.DateTimeField(blank=True, null=True)),
                ("confidence", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("verdict", models.CharField(blank=True, max_length=80)),
                ("summary", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sentinel_threat_intelligence", to=settings.AUTH_USER_MODEL)),
                ("workspace", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="threat_intelligence", to="api.institutionworkspace")),
            ],
            options={"ordering": ["-retrieved_at"]},
        ),
        migrations.AddConstraint(model_name="workspacemembership", constraint=models.UniqueConstraint(fields=("workspace", "user"), name="unique_workspace_member")),
        migrations.AddIndex(model_name="workspacemembership", index=models.Index(fields=["user", "role"], name="api_ws_member_user_role_idx")),
        migrations.AddConstraint(model_name="researchproject", constraint=models.UniqueConstraint(fields=("workspace", "slug"), name="unique_project_slug_per_workspace")),
        migrations.AddConstraint(model_name="projectmembership", constraint=models.UniqueConstraint(fields=("project", "user"), name="unique_project_member")),
        migrations.AddIndex(model_name="threatintelligencerecord", index=models.Index(fields=["indicator_type", "indicator"], name="api_ti_indicator_idx")),
        migrations.AddIndex(model_name="threatintelligencerecord", index=models.Index(fields=["workspace", "retrieved_at"], name="api_ti_workspace_time_idx")),
    ]
