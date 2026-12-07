from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework.test import APIClient

from api.models import Alert, AuditEvent, DatasetRecord, DetectionRun


class WorkspaceIsolationAndApprovalTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.analyst_group, _ = Group.objects.get_or_create(name="Security Analyst")
        self.evaluator_group, _ = Group.objects.get_or_create(name="Research Evaluator")
        self.admin_group, _ = Group.objects.get_or_create(name="Administrator")

        self.analyst = User.objects.create_user(username="analyst-one", password="Strong-Test-Password-2026!")
        self.analyst.groups.add(self.analyst_group)
        self.other_analyst = User.objects.create_user(username="analyst-two", password="Strong-Test-Password-2026!")
        self.other_analyst.groups.add(self.analyst_group)
        self.evaluator = User.objects.create_user(username="evaluator-one", password="Strong-Test-Password-2026!")
        self.evaluator.groups.add(self.evaluator_group)
        self.admin = User.objects.create_user(username="admin-one", password="Strong-Test-Password-2026!")
        self.admin.groups.add(self.admin_group)

        self.own_dataset = DatasetRecord.objects.create(
            name="Analyst one dataset",
            file_name="one.csv",
            target_column="Label",
            status=DatasetRecord.Status.VALIDATED,
            validation_report={"basic_checks_passed": True},
            notes="Reviewed duplicate headers and scenario-sensitive fields.",
            created_by=self.analyst,
        )
        self.other_dataset = DatasetRecord.objects.create(
            name="Analyst two dataset",
            file_name="two.csv",
            target_column="Label",
            status=DatasetRecord.Status.APPROVED,
            validation_report={"basic_checks_passed": True},
            created_by=self.other_analyst,
        )
        self.own_run = DetectionRun.objects.create(
            dataset=self.own_dataset,
            model_version="sentinelai-baseline-v1",
            created_by=self.analyst,
        )
        self.other_run = DetectionRun.objects.create(
            dataset=self.other_dataset,
            model_version="sentinelai-baseline-v1",
            created_by=self.other_analyst,
        )
        self.other_alert = Alert.objects.create(
            detection_run=self.other_run,
            record_reference=1,
            predicted_label="DDoS",
            severity=Alert.Severity.HIGH,
            confidence=Decimal("0.900000"),
        )

    def test_analyst_lists_only_owned_datasets_runs_and_alerts(self):
        client = APIClient()
        client.force_authenticate(self.analyst)

        datasets = client.get("/api/datasets/")
        runs = client.get("/api/runs/")
        alerts = client.get("/api/alerts/")
        self.assertEqual(datasets.status_code, 200)
        self.assertEqual(runs.status_code, 200)
        self.assertEqual(alerts.status_code, 200)
        dataset_rows = datasets.data.get("results", datasets.data) if isinstance(datasets.data, dict) else datasets.data
        run_rows = runs.data.get("results", runs.data) if isinstance(runs.data, dict) else runs.data
        alert_rows = alerts.data.get("results", alerts.data) if isinstance(alerts.data, dict) else alerts.data
        self.assertEqual([row["id"] for row in dataset_rows], [str(self.own_dataset.pk)])
        self.assertEqual([row["id"] for row in run_rows], [str(self.own_run.pk)])
        self.assertEqual(alert_rows, [])

    def test_analyst_cannot_open_investigation_for_another_users_alert(self):
        client = APIClient()
        client.force_authenticate(self.analyst)
        response = client.post(
            "/api/investigations/",
            {"alert": str(self.other_alert.pk), "notes": "Cross-account access attempt"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("another user's alert", str(response.data))

    def test_research_evaluator_can_read_but_cannot_mutate_records(self):
        client = APIClient()
        client.force_authenticate(self.evaluator)
        read_response = client.get("/api/datasets/")
        write_response = client.post(
            "/api/datasets/",
            {"name": "Not allowed", "file_name": "not-allowed.csv"},
            format="json",
        )
        self.assertEqual(read_response.status_code, 200)
        self.assertEqual(write_response.status_code, 403)

    def test_only_administrator_can_approve_a_validated_dataset(self):
        client = APIClient()
        client.force_authenticate(self.analyst)
        denied = client.post(f"/api/datasets/{self.own_dataset.pk}/approve/", {}, format="json")
        self.assertEqual(denied.status_code, 403)

        client.force_authenticate(self.admin)
        approved = client.post(f"/api/datasets/{self.own_dataset.pk}/approve/", {}, format="json")
        self.assertEqual(approved.status_code, 200)
        self.own_dataset.refresh_from_db()
        self.assertEqual(self.own_dataset.status, DatasetRecord.Status.APPROVED)
        self.assertTrue(AuditEvent.objects.filter(
            entity_type="DatasetRecord",
            entity_id=str(self.own_dataset.pk),
            action=AuditEvent.Action.STATUS_CHANGE,
            actor=self.admin,
        ).exists())

    def test_dataset_approval_rejects_unvalidated_records(self):
        pending = DatasetRecord.objects.create(
            name="Pending dataset",
            file_name="pending.csv",
            target_column="Label",
            status=DatasetRecord.Status.PENDING,
            validation_report={"basic_checks_passed": False},
            created_by=self.analyst,
        )
        client = APIClient()
        client.force_authenticate(self.admin)
        response = client.post(f"/api/datasets/{pending.pk}/approve/", {}, format="json")
        self.assertEqual(response.status_code, 409)
        pending.refresh_from_db()
        self.assertEqual(pending.status, DatasetRecord.Status.PENDING)
