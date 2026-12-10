import uuid

from django.conf import settings
from django.db import models


class InstitutionWorkspace(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_institution_workspaces")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class WorkspaceMembership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        ADMIN = "admin", "Workspace administrator"
        ANALYST = "analyst", "Security analyst"
        RESEARCHER = "researcher", "Researcher"
        VIEWER = "viewer", "Read-only viewer"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(InstitutionWorkspace, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="institution_memberships")
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.VIEWER)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["workspace", "user"], name="unique_workspace_member")]
        indexes = [models.Index(fields=["user", "role"], name="api_ws_member_user_role_idx")]

    def __str__(self):
        return f"{self.user} · {self.workspace} · {self.role}"


class ResearchProject(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        COMPLETED = "completed", "Completed"
        ARCHIVED = "archived", "Archived"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(InstitutionWorkspace, on_delete=models.PROTECT, null=True, blank=True, related_name="projects")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sentinel_research_projects")
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [models.UniqueConstraint(fields=["workspace", "slug"], name="unique_project_slug_per_workspace")]

    def __str__(self):
        return self.title


class ProjectMembership(models.Model):
    class Role(models.TextChoices):
        MANAGER = "manager", "Project manager"
        ANALYST = "analyst", "Analyst"
        RESEARCHER = "researcher", "Researcher"
        VIEWER = "viewer", "Read-only viewer"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(ResearchProject, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sentinel_project_roles")
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.VIEWER)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["project", "user"], name="unique_project_member")]


class ThreatIntelligenceRecord(models.Model):
    class IndicatorType(models.TextChoices):
        IPV4 = "ipv4", "IPv4 address"
        DOMAIN = "domain", "Domain"
        URL = "url", "URL"
        FILE_HASH = "file_hash", "File hash"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(InstitutionWorkspace, on_delete=models.CASCADE, null=True, blank=True, related_name="threat_intelligence")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sentinel_threat_intelligence")
    indicator_type = models.CharField(max_length=16, choices=IndicatorType.choices)
    indicator = models.CharField(max_length=2048)
    provider = models.CharField(max_length=40)
    source_url = models.URLField(max_length=2048, blank=True)
    retrieved_at = models.DateTimeField()
    expires_at = models.DateTimeField(null=True, blank=True)
    confidence = models.PositiveSmallIntegerField(null=True, blank=True)
    verdict = models.CharField(max_length=80, blank=True)
    summary = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-retrieved_at"]
        indexes = [
            models.Index(fields=["indicator_type", "indicator"], name="api_ti_indicator_idx"),
            models.Index(fields=["workspace", "retrieved_at"], name="api_ti_workspace_time_idx"),
        ]

    def __str__(self):
        return f"{self.indicator_type}: {self.indicator}"


class WorkspaceInvitation(models.Model):
    """Single-use, email-bound invitation to join an institution workspace."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(
        InstitutionWorkspace, on_delete=models.CASCADE, related_name="invitations"
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="sent_workspace_invitations",
    )
    email = models.EmailField(max_length=254)
    role = models.CharField(
        max_length=16,
        choices=[
            ("admin", "Workspace administrator"),
            ("analyst", "Security analyst"),
            ("researcher", "Researcher"),
            ("viewer", "Read-only viewer"),
        ],
        default="viewer",
    )
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["workspace", "email", "expires_at"], name="api_ws_invite_lookup_idx"),
        ]

    def __str__(self):
        return f"{self.email} · {self.workspace} · {self.role}"

