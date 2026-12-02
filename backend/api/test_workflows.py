from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory
from rest_framework.test import APIClient, APITestCase

from .admin import DatasetRecordAdmin
from .models import Alert, AuditEvent, DatasetRecord, DetectionRun, Investigation


User = get_user_model()


class SentinelWorkflowAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="analyst", password="test-password-123")
        group, _ = Group.objects.get_or_create(name="Security Analyst")
        self.user.groups.add(group)
        self.client.force_authenticate(user=self.user)

    def create_dataset(self):
        dataset = DatasetRecord.objects.create(
            name="CICIDS2017 sample",
            source="CICIDS2017",
            file_name="sample.csv",
            target_column="Label",
            created_by=self.user,
        )
        return str(dataset.pk)

    def test_analyst_can_update_dataset_and_event_is_audited(self):
        dataset_id = self.create_dataset()
        response = self.client.patch(
            f"/api/datasets/{dataset_id}/", {"notes": "Reviewed provenance."}, format="json"
        )
        self.assertEqual(response.status_code, 200, response.data)
        dataset = DatasetRecord.objects.get(pk=dataset_id)
        self.assertEqual(dataset.notes, "Reviewed provenance.")
        event = AuditEvent.objects.get(
            entity_id=str(dataset.pk), action=AuditEvent.Action.UPDATE
        )
        self.assertEqual(event.actor, self.user)

    def test_dataset_research_approval_cannot_be_set_through_the_api(self):
        dataset_id = self.create_dataset()
        response = self.client.patch(
            f"/api/datasets/{dataset_id}/", {"status": "approved"}, format="json"
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(
            DatasetRecord.objects.get(pk=dataset_id).status,
            DatasetRecord.Status.PENDING,
        )

    def test_admin_dataset_approval_change_is_audited(self):
        admin_user = User.objects.create_superuser(
            username="site-admin", email="admin@example.test", password="test-password-123"
        )
        dataset_id = self.create_dataset()
        dataset = DatasetRecord.objects.get(pk=dataset_id)
        dataset.source_file = SimpleUploadedFile(
            "approved.csv", b"Flow Duration,Label\\n10,BENIGN\\n20,DoS\\n",
            content_type="text/csv",
        )
        dataset.validation_report = {"basic_checks_passed": True}
        dataset.notes = "Reviewed feature meanings and leakage risks; approval is for the documented research split only."
        dataset.status = DatasetRecord.Status.APPROVED
        request = RequestFactory().post("/admin/api/datasetrecord/")
        request.user = admin_user
        DatasetRecordAdmin(DatasetRecord, admin.site).save_model(
            request, dataset, form=None, change=True
        )
        event = AuditEvent.objects.get(
            entity_id=str(dataset.pk), action=AuditEvent.Action.STATUS_CHANGE
        )
        self.assertEqual(event.metadata["previous_status"], "pending")
        self.assertEqual(event.metadata["status"], "approved")
        self.assertEqual(event.actor, admin_user)
        dataset.source_file.delete(save=False)

    def test_admin_cannot_approve_dataset_without_stored_csv(self):
        admin_user = User.objects.create_superuser(
            username="approval-admin", email="approval@example.test", password="test-password-123"
        )
        dataset_id = self.create_dataset()
        dataset = DatasetRecord.objects.get(pk=dataset_id)
        dataset.validation_report = {"basic_checks_passed": True}
        dataset.notes = "Reviewed feature semantics and leakage risks."
        dataset.status = DatasetRecord.Status.APPROVED
        request = RequestFactory().post("/admin/api/datasetrecord/")
        request.user = admin_user
        with self.assertRaisesRegex(ValidationError, "stored CSV"):
            DatasetRecordAdmin(DatasetRecord, admin.site).save_model(
                request, dataset, form=None, change=True
            )
        self.assertEqual(
            DatasetRecord.objects.get(pk=dataset_id).status,
            DatasetRecord.Status.PENDING,
        )

    def test_dataset_metadata_cannot_be_created_without_validated_csv_upload(self):
        response = self.client.post(
            "/api/datasets/",
            {"name": "unverified", "file_name": "made-up.csv", "sha256": "f" * 64},
            format="json",
        )
        self.assertEqual(response.status_code, 405)
        self.assertEqual(DatasetRecord.objects.count(), 0)

    def test_analyst_can_upload_and_register_a_structurally_valid_csv(self):
        uploaded = SimpleUploadedFile(
            "tiny-benchmark.csv",
            b"Flow Duration,Label\n10,BENIGN\n20,DoS\n",
            content_type="text/csv",
        )
        response = self.client.post(
            "/api/datasets/upload/",
            {
                "file": uploaded,
                "name": "Tiny benchmark",
                "source": "CICIDS2017",
                "target_column": "Label",
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 201, response.data)
        dataset = DatasetRecord.objects.get(pk=response.data["id"])
        self.assertEqual(dataset.status, DatasetRecord.Status.VALIDATED)
        self.assertEqual(dataset.row_count, 2)
        self.assertEqual(dataset.validation_report["class_distribution"], {"BENIGN": 1, "DoS": 1})
        self.assertTrue(dataset.source_file.storage.exists(dataset.source_file.name))
        event = AuditEvent.objects.get(entity_id=str(dataset.pk))
        self.assertEqual(event.action, AuditEvent.Action.CREATE)
        self.assertEqual(event.metadata["sha256"], dataset.sha256)
        dataset.source_file.delete(save=False)

    def test_dataset_upload_reports_schema_flags_without_auto_excluding_columns(self):
        uploaded = SimpleUploadedFile(
            "review-flags.csv",
            b"""Flow ID,Timestamp,Flow Duration,Label
flow-1,2026-01-01,10,BENIGN
flow-2,2026-01-02,20,DoS
""",
            content_type="text/csv",
        )
        response = self.client.post(
            "/api/datasets/upload/",
            {"file": uploaded, "name": "Schema review fixture", "target_column": "Label"},
            format="multipart",
        )
        self.assertEqual(response.status_code, 201, response.data)
        dataset = DatasetRecord.objects.get(pk=response.data["id"])
        findings = dataset.validation_report["feature_schema_audit"]["findings"]
        flagged_columns = {finding["column"] for finding in findings}
        self.assertEqual(flagged_columns, {"Flow ID", "Timestamp"})
        self.assertEqual(dataset.validation_report["feature_schema_audit"]["automatic_exclusions"], [])
        dataset.source_file.delete(save=False)

    def test_dataset_records_cannot_be_deleted_through_api(self):
        dataset_id = self.create_dataset()
        response = self.client.delete(f"/api/datasets/{dataset_id}/")
        self.assertEqual(response.status_code, 405)
        self.assertTrue(DatasetRecord.objects.filter(pk=dataset_id).exists())

    def valid_run_configuration(self):
        return {
            "benign_label": "BENIGN",
            "feature_decisions": {},
            "provenance": {
                "dataset_version": "test-v1",
                "source_url": "https://example.org/dataset",
                "licence": "Synthetic test fixture",
                "download_date": "2026-12-02",
            },
        }

    def test_analyst_can_queue_detection_run_but_cannot_set_completion_state(self):
        dataset_id = self.create_dataset()
        dataset = DatasetRecord.objects.get(pk=dataset_id)
        dataset.source_file = SimpleUploadedFile(
            "sample.csv", b"Flow Duration,Label\\n10,BENIGN\\n20,DoS\\n",
            content_type="text/csv",
        )
        dataset.status = DatasetRecord.Status.APPROVED
        dataset.save()
        response = self.client.post(
            "/api/runs/",
            {
                "dataset": dataset_id,
                "model_version": "sentinelai-baseline-v1",
                "configuration": self.valid_run_configuration(),
                "status": "completed",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        run = DetectionRun.objects.get(pk=response.data["id"])
        self.assertEqual(run.status, DetectionRun.Status.QUEUED)
        self.assertEqual(run.created_by, self.user)
        self.assertEqual(run.configuration["benign_label"], "BENIGN")
        dataset.source_file.delete(save=False)

    def test_detection_run_is_rejected_until_dataset_is_research_approved(self):
        dataset_id = self.create_dataset()
        response = self.client.post(
            "/api/runs/",
            {
                "dataset": dataset_id,
                "model_version": "sentinelai-baseline-v1",
                "configuration": self.valid_run_configuration(),
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("research approval", str(response.data).lower())

    def test_detection_run_requires_explicit_validated_configuration(self):
        dataset_id = self.create_dataset()
        dataset = DatasetRecord.objects.get(pk=dataset_id)
        dataset.source_file = SimpleUploadedFile(
            "sample.csv", b"Flow Duration,Label\\n10,BENIGN\\n20,DoS\\n",
            content_type="text/csv",
        )
        dataset.status = DatasetRecord.Status.APPROVED
        dataset.save()
        response = self.client.post(
            "/api/runs/",
            {"dataset": dataset_id, "model_version": "sentinelai-baseline-v1"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("configuration", str(response.data).lower())
        dataset.source_file.delete(save=False)

    def test_detection_run_rejects_invalid_dataset_provenance(self):
        dataset_id = self.create_dataset()
        dataset = DatasetRecord.objects.get(pk=dataset_id)
        dataset.source_file = SimpleUploadedFile(
            "sample.csv", b"Flow Duration,Label\\n10,BENIGN\\n20,DoS\\n",
            content_type="text/csv",
        )
        dataset.status = DatasetRecord.Status.APPROVED
        dataset.save()
        configuration = self.valid_run_configuration()
        configuration["provenance"]["download_date"] = "not-a-date"
        response = self.client.post(
            "/api/runs/",
            {
                "dataset": dataset_id,
                "model_version": "sentinelai-baseline-v1",
                "configuration": configuration,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("download_date", str(response.data))
        dataset.source_file.delete(save=False)

    def test_alerts_are_not_manually_created_and_analysts_can_open_investigations(self):
        dataset_id = self.create_dataset()
        run = DetectionRun.objects.create(
            dataset_id=dataset_id, model_version="baseline-rf-v1", created_by=self.user
        )
        blocked_alert = self.client.post(
            "/api/alerts/",
            {
                "detection_run": str(run.pk),
                "record_reference": 17,
                "predicted_label": "DoS",
                "severity": "high",
                "confidence": "0.970000",
            },
            format="json",
        )
        self.assertEqual(blocked_alert.status_code, 405)
        alert = Alert.objects.create(
            detection_run=run,
            record_reference=17,
            predicted_label="DoS",
            severity="high",
            confidence="0.970000",
        )
        alert_id = str(alert.pk)
        investigation_response = self.client.post(
            "/api/investigations/",
            {"alert": alert_id, "notes": "Initial analyst review."},
            format="json",
        )
        self.assertEqual(investigation_response.status_code, 201, investigation_response.data)
        self.assertTrue(Investigation.objects.filter(alert_id=alert_id).exists())

    def test_alert_status_changes_create_audit_event(self):
        dataset_id = self.create_dataset()
        run = DetectionRun.objects.create(
            dataset_id=dataset_id, model_version="baseline-rf-v1", created_by=self.user
        )
        alert = Alert.objects.create(
            detection_run=run, record_reference=9, predicted_label="PortScan",
            severity="medium", confidence="0.800000",
        )
        response = self.client.patch(
            f"/api/alerts/{alert.pk}/", {"status": "investigating"}, format="json"
        )
        self.assertEqual(response.status_code, 200, response.data)
        event = AuditEvent.objects.filter(
            entity_type="Alert", entity_id=str(alert.pk),
            action=AuditEvent.Action.STATUS_CHANGE,
        ).latest("created_at")
        self.assertEqual(event.metadata["previous_status"], "new")
        self.assertEqual(event.metadata["status"], "investigating")

    def test_analysts_cannot_modify_model_generated_alert_evidence(self):
        dataset_id = self.create_dataset()
        run = DetectionRun.objects.create(
            dataset_id=dataset_id, model_version="sentinelai-baseline-v1", created_by=self.user
        )
        alert = Alert.objects.create(
            detection_run=run,
            record_reference=21,
            predicted_label="DoS",
            severity="high",
            confidence="0.970000",
            explanation={"shap": {"top_features": [{"feature": "Flow Duration", "shap_value": 0.5}]}},
        )
        response = self.client.patch(
            f"/api/alerts/{alert.pk}/",
            {
                "predicted_label": "BENIGN",
                "severity": "low",
                "confidence": "0.100000",
                "explanation": {},
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        alert.refresh_from_db()
        self.assertEqual(alert.predicted_label, "DoS")
        self.assertEqual(alert.severity, "high")
        self.assertEqual(str(alert.confidence), "0.970000")
        self.assertIn("shap", alert.explanation)

    def test_overview_returns_persisted_counts(self):
        self.create_dataset()
        response = self.client.get("/api/overview/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["datasets"], 1)
        self.assertEqual(response.data["validated_datasets"], 0)

    def test_audit_endpoint_is_read_only(self):
        response = self.client.post(
            "/api/audit-events/",
            {"action": "create", "entity_type": "Alert", "entity_id": "x", "summary": "fake"},
            format="json",
        )
        self.assertEqual(response.status_code, 405)
        self.assertEqual(AuditEvent.objects.count(), 0)

    def test_research_evaluator_can_read_audit_but_cannot_mutate_workflows(self):
        evaluator = User.objects.create_user(username="evaluator", password="test-password-123")
        group, _ = Group.objects.get_or_create(name="Research Evaluator")
        evaluator.groups.add(group)
        self.client.force_authenticate(user=evaluator)
        self.assertEqual(self.client.get("/api/audit-events/").status_code, 200)
        self.assertEqual(
            self.client.post(
                "/api/datasets/",
                {"name": "blocked", "file_name": "blocked.csv"},
                format="json",
            ).status_code,
            403,
        )

    def test_session_login_requires_csrf_and_logout_clears_session(self):
        client = APIClient(enforce_csrf_checks=True)
        user = User.objects.create_user(username="session-user", password="correct-password")
        analyst_group, _ = Group.objects.get_or_create(name="Security Analyst")
        user.groups.add(analyst_group)
        csrf_response = client.get("/api/auth/csrf/")
        self.assertEqual(csrf_response.status_code, 200)
        token = csrf_response.data["csrfToken"]

        blocked = client.post(
            "/api/auth/login/",
            {"username": "session-user", "password": "correct-password"},
            format="json",
        )
        self.assertEqual(blocked.status_code, 403)

        login_response = client.post(
            "/api/auth/login/",
            {"username": "session-user", "password": "correct-password"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(login_response.status_code, 200, login_response.data)
        self.assertTrue(client.get("/api/auth/session/").data["authenticated"])

        refreshed_csrf = client.get("/api/auth/csrf/").data["csrfToken"]
        logout_response = client.post(
            "/api/auth/logout/", {}, format="json", HTTP_X_CSRFTOKEN=refreshed_csrf
        )
        self.assertEqual(logout_response.status_code, 200)
        self.assertFalse(client.get("/api/auth/session/").data["authenticated"])

    def test_invalid_session_credentials_are_rejected(self):
        client = APIClient()
        response = client.post(
            "/api/auth/login/",
            {"username": "unknown", "password": "wrong"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    def test_user_without_sentinel_role_cannot_start_a_session(self):
        client = APIClient(enforce_csrf_checks=True)
        User.objects.create_user(username="unassigned", password="correct-password")
        token = client.get("/api/auth/csrf/").data["csrfToken"]
        response = client.post(
            "/api/auth/login/",
            {"username": "unassigned", "password": "correct-password"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn("workspace role", response.data["detail"])

    def test_unauthenticated_user_cannot_access_research_data(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get("/api/overview/").status_code, 403)
        self.assertEqual(self.client.get("/api/datasets/").status_code, 403)
