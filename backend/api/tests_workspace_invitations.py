from urllib.parse import parse_qs, urlparse
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from .workspace_models import InstitutionWorkspace, WorkspaceMembership
from .models import Subscription


class WorkspaceInvitationLifecycleTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            username="invite-owner", email="invite-owner@example.invalid",
            password="Long-Unique-Password-2026!",
        )
        self.member = User.objects.create_user(
            username="invite-member", email="invite-member@example.invalid",
            password="Long-Unique-Password-2026!",
        )
        self.other = User.objects.create_user(
            username="invite-other", email="other@example.invalid",
            password="Long-Unique-Password-2026!",
        )
        role, _ = Group.objects.get_or_create(name="Research Evaluator")
        for user in (self.owner, self.member, self.other):
            user.groups.add(role)
        self.workspace = InstitutionWorkspace.objects.create(
            name="Invitation Research Lab", slug="invitation-research-lab", owner=self.owner,
        )
        WorkspaceMembership.objects.create(
            workspace=self.workspace, user=self.owner, role=WorkspaceMembership.Role.OWNER,
        )

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        DEFAULT_FROM_EMAIL="SentinelAI <test@example.invalid>",
        FRONTEND_BASE_URL="https://sentinelai-preview.example.invalid",
    )
    def test_invitation_is_email_bound_and_single_use(self):
        self.client.force_authenticate(self.owner)
        sent = self.client.post(
            f"/api/workspaces/{self.workspace.pk}/invitations/",
            {"email": self.member.email, "role": "researcher"}, format="json",
        )
        self.assertEqual(sent.status_code, 201)
        self.assertEqual(len(mail.outbox), 1)
        link = next(
            line for line in mail.outbox[0].body.splitlines()
            if "workspace-invite=1" in line
        )
        token = parse_qs(urlparse(link).query)["token"][0]

        self.client.force_authenticate(self.other)
        denied = self.client.post("/api/workspace-invitations/accept/", {"token": token}, format="json")
        self.assertEqual(denied.status_code, 403)
        self.assertFalse(WorkspaceMembership.objects.filter(workspace=self.workspace, user=self.other).exists())

        self.client.force_authenticate(self.member)
        accepted = self.client.post("/api/workspace-invitations/accept/", {"token": token}, format="json")
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(accepted.data["role"], "researcher")
        self.assertTrue(WorkspaceMembership.objects.filter(
            workspace=self.workspace, user=self.member, role="researcher",
        ).exists())
        replay = self.client.post("/api/workspace-invitations/accept/", {"token": token}, format="json")
        self.assertEqual(replay.status_code, 400)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        DEFAULT_FROM_EMAIL="SentinelAI <test@example.invalid>",
        FRONTEND_BASE_URL="https://sentinelai-preview.example.invalid",
    )
    def test_workspace_owner_can_list_and_revoke_pending_invitation(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post(
            f"/api/workspaces/{self.workspace.pk}/invitations/",
            {"email": self.member.email, "role": "viewer"}, format="json",
        )
        self.assertEqual(created.status_code, 201)
        listing = self.client.get(f"/api/workspaces/{self.workspace.pk}/invitations/")
        self.assertEqual(len(listing.data), 1)
        invitation_id = listing.data[0]["id"]
        revoked = self.client.post(
            f"/api/workspace-invitations/{invitation_id}/revoke/", {}, format="json",
        )
        self.assertEqual(revoked.status_code, 200)
        self.assertEqual(self.client.get(
            f"/api/workspaces/{self.workspace.pk}/invitations/"
        ).data, [])
