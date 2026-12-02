from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework.test import APIClient


User = get_user_model()


class SentinelRolePermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.analyst_group, _ = Group.objects.get_or_create(name="Security Analyst")
        self.evaluator_group, _ = Group.objects.get_or_create(name="Research Evaluator")

    def make_user(self, username, *, staff=False, superuser=False, group=None):
        user = User.objects.create_user(
            username=username,
            password="test-password-123",
            is_staff=staff,
            is_superuser=superuser,
        )
        if group:
            user.groups.add(group)
        return user

    def test_staff_without_sentinel_role_is_denied_workspace_access(self):
        user = self.make_user("staff-only", staff=True)
        self.client.force_authenticate(user=user)

        self.assertEqual(self.client.get("/api/datasets/").status_code, 403)
        self.assertEqual(self.client.get("/api/overview/").status_code, 403)

    def test_security_analyst_can_access_analyst_and_research_endpoints(self):
        user = self.make_user("analyst", group=self.analyst_group)
        self.client.force_authenticate(user=user)

        self.assertEqual(self.client.get("/api/datasets/").status_code, 200)
        self.assertEqual(self.client.get("/api/overview/").status_code, 200)

    def test_research_evaluator_has_read_only_research_access(self):
        user = self.make_user("evaluator", group=self.evaluator_group)
        self.client.force_authenticate(user=user)

        self.assertEqual(self.client.get("/api/overview/").status_code, 200)
        self.assertEqual(self.client.get("/api/audit-events/").status_code, 200)
        self.assertEqual(self.client.get("/api/datasets/").status_code, 403)

    def test_superuser_retains_emergency_administrator_access(self):
        user = self.make_user("root", staff=True, superuser=True)
        self.client.force_authenticate(user=user)

        self.assertEqual(self.client.get("/api/datasets/").status_code, 200)
        self.assertEqual(self.client.get("/api/overview/").status_code, 200)
