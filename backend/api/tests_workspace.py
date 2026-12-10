from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APITestCase

from .workspace_models import InstitutionWorkspace, WorkspaceMembership, ResearchProject, ThreatIntelligenceRecord
from .models import Subscription
from .threat_intel import validate_indicator


class WorkspaceAndProjectTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="workspace-owner", password="test-password-123")
        self.member = User.objects.create_user(username="workspace-member", password="test-password-123")
        self.outsider = User.objects.create_user(username="workspace-outsider", password="test-password-123")
        role, _ = Group.objects.get_or_create(name="Security Analyst")
        for user in (self.owner, self.member, self.outsider):
            user.groups.add(role)
            Subscription.objects.create(
                user=user, plan_code="researcher_monthly", status=Subscription.Status.ACTIVE,
                starts_at=timezone.now(), expires_at=timezone.now() + timedelta(days=30),
            )

    def test_workspace_owner_is_added_as_owner_and_outsider_cannot_read(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post("/api/workspaces/", {"name": "University Lab", "slug": "university-lab"}, format="json")
        self.assertEqual(created.status_code, 201)
        workspace = InstitutionWorkspace.objects.get(pk=created.data["id"])
        self.assertTrue(WorkspaceMembership.objects.filter(workspace=workspace, user=self.owner, role="owner").exists())
        self.client.force_authenticate(self.outsider)
        listing = self.client.get("/api/workspaces/")
        self.assertEqual(listing.status_code, 200)
        records = listing.data.get("results", listing.data) if isinstance(listing.data, dict) else listing.data
        self.assertEqual(len(records), 0)

    def test_workspace_member_can_read_but_viewer_cannot_create_project(self):
        workspace = InstitutionWorkspace.objects.create(name="Research Lab", slug="research-lab", owner=self.owner)
        WorkspaceMembership.objects.create(workspace=workspace, user=self.owner, role="owner")
        WorkspaceMembership.objects.create(workspace=workspace, user=self.member, role="viewer")
        self.client.force_authenticate(self.member)
        visible = self.client.get("/api/workspaces/")
        self.assertEqual(visible.status_code, 200)
        created = self.client.post("/api/projects/", {"workspace": str(workspace.pk), "title": "External validation", "slug": "external-validation"}, format="json")
        self.assertEqual(created.status_code, 400)

    def test_workspace_owner_can_add_a_member_and_viewer_cannot_manage_members(self):
        workspace = InstitutionWorkspace.objects.create(name="Shared Lab", slug="shared-lab", owner=self.owner)
        WorkspaceMembership.objects.create(workspace=workspace, user=self.owner, role="owner")
        self.client.force_authenticate(self.owner)
        response = self.client.post(f"/api/workspaces/{workspace.pk}/members/", {"user": self.member.pk, "role": "researcher"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.client.force_authenticate(self.member)
        denied = self.client.post(f"/api/workspaces/{workspace.pk}/members/", {"user": self.outsider.pk, "role": "viewer"}, format="json")
        self.assertEqual(denied.status_code, 403)

    def test_unentitled_user_cannot_create_workspace(self):
        user = get_user_model().objects.create_user(username="free-workspace-user", password="test-password-123")
        analyst, _ = Group.objects.get_or_create(name="Security Analyst")
        user.groups.add(analyst)
        self.client.force_authenticate(user)
        response = self.client.post("/api/workspaces/", {"name": "No Entitlement", "slug": "no-entitlement"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_expired_or_free_researcher_can_read_but_not_mutate_workspaces(self):
        user = get_user_model().objects.create_user(username="free-workspace-reader", password="test-password-123")
        role, _ = Group.objects.get_or_create(name="Security Analyst")
        user.groups.add(role)
        self.client.force_authenticate(user)
        listing = self.client.get("/api/workspaces/")
        self.assertEqual(listing.status_code, 200)
        create = self.client.post("/api/workspaces/", {"name": "Blocked Lab", "slug": "blocked-lab"}, format="json")
        self.assertEqual(create.status_code, 403)

    def test_project_membership_change_is_audited(self):
        from .models import AuditEvent
        project = ResearchProject.objects.create(owner=self.owner, title="Audited project", slug="audited-project")
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/projects/{project.pk}/members/",
            {"username": self.member.username, "role": "researcher"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(AuditEvent.objects.filter(entity_type="ProjectMembership", summary__icontains=self.member.username).exists())

    def test_project_records_are_owner_scoped(self):
        project = ResearchProject.objects.create(owner=self.owner, title="Private project", slug="private-project")
        self.client.force_authenticate(self.outsider)
        response = self.client.get("/api/projects/")
        self.assertEqual(response.status_code, 200)
        records = response.data.get("results", response.data) if isinstance(response.data, dict) else response.data
        self.assertEqual(len(records), 0)


class ThreatIndicatorValidationTests(APITestCase):
    def test_only_global_ipv4_is_accepted(self):
        self.assertEqual(validate_indicator("ipv4", "8.8.8.8"), "8.8.8.8")
        with self.assertRaises(ValueError):
            validate_indicator("ipv4", "127.0.0.1")

    def test_domain_and_hash_are_normalised_and_validated(self):
        self.assertEqual(validate_indicator("domain", "Example.COM"), "example.com")
        self.assertEqual(validate_indicator("file_hash", "a" * 64), "a" * 64)
        with self.assertRaises(ValueError):
            validate_indicator("file_hash", "not-a-hash")

    def test_unconfigured_provider_does_not_create_fake_intelligence(self):
        from unittest.mock import patch
        from .threat_intel import ThreatIntelUnavailable, enrich_with_virustotal
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(ThreatIntelUnavailable):
                enrich_with_virustotal("ipv4", "8.8.8.8")
