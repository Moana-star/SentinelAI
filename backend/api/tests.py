from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone


class HealthCheckTests(TestCase):
    def test_health_endpoint_returns_ok(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["service"], "SentinelAI API")


from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient, APITestCase
from .research_audit import audit_research_csv
from .models import Alert, CaseEvent, CrossDatasetEvaluation, DatasetRecord, DetectionRun, EvidenceAttachment, Investigation, InvestigationEvent, SecurityCase, Subscription, UserNotification


class InvestigationTimelineTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="timeline-owner", password="test-password-123")
        self.other = User.objects.create_user(username="timeline-other", password="test-password-123")
        analyst, _ = Group.objects.get_or_create(name="Security Analyst")
        self.owner.groups.add(analyst)
        self.other.groups.add(analyst)
        dataset = DatasetRecord.objects.create(
            name="Owner dataset", source="test", file_name="sample.csv",
            created_by=self.owner, status=DatasetRecord.Status.APPROVED,
        )
        run = DetectionRun.objects.create(
            dataset=dataset, model_version="sentinelai-baseline-v1", created_by=self.owner,
        )
        alert = Alert.objects.create(
            detection_run=run, record_reference=1, predicted_label="TestAttack",
            severity=Alert.Severity.LOW, confidence="0.500000",
        )
        self.investigation = Investigation.objects.create(alert=alert)

    def test_owner_can_add_and_read_append_only_note(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/investigation-events/", {
            "investigation": str(self.investigation.pk),
            "message": "Reviewed the model evidence and requested a second review.",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["event_type"], InvestigationEvent.EventType.NOTE)
        self.assertEqual(response.data["actor_username"], self.owner.username)
        self.assertEqual(InvestigationEvent.objects.filter(investigation=self.investigation).count(), 1)

    def test_other_user_cannot_read_or_add_note_to_investigation(self):
        self.client.force_authenticate(self.other)
        listing = self.client.get("/api/investigation-events/")
        self.assertEqual(listing.status_code, 200)
        listed_events = listing.data.get("results", listing.data) if isinstance(listing.data, dict) else listing.data
        self.assertEqual(len(listed_events), 0)
        create = self.client.post("/api/investigation-events/", {
            "investigation": str(self.investigation.pk), "message": "Unauthorised note",
        }, format="json")
        self.assertEqual(create.status_code, 400)
        self.assertEqual(InvestigationEvent.objects.count(), 0)

    def test_opening_investigation_records_created_event_and_initial_note(self):
        self.client.force_authenticate(self.owner)
        second_alert = Alert.objects.create(
            detection_run=self.investigation.alert.detection_run, record_reference=2,
            predicted_label="AnotherTestAttack", severity=Alert.Severity.LOW, confidence="0.600000",
        )
        response = self.client.post("/api/investigations/", {
            "alert": str(second_alert.pk),
            "notes": "Check the source record and compare the feature explanation.",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        events = InvestigationEvent.objects.filter(investigation_id=response.data["id"])
        self.assertEqual(events.count(), 2)
        self.assertEqual(events.filter(event_type=InvestigationEvent.EventType.CREATED).count(), 1)
        self.assertEqual(events.filter(event_type=InvestigationEvent.EventType.NOTE).count(), 1)

    def test_status_change_is_added_to_investigation_timeline(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f"/api/investigations/{self.investigation.pk}/",
            {"status": Investigation.Status.INVESTIGATING}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        event = InvestigationEvent.objects.get(investigation=self.investigation)
        self.assertEqual(event.event_type, InvestigationEvent.EventType.STATUS_CHANGED)
        self.assertIn("open", event.message)
        self.assertIn("investigating", event.message)

    def test_timeline_events_cannot_be_edited_or_deleted(self):
        event = InvestigationEvent.objects.create(
            investigation=self.investigation, actor=self.owner,
            event_type=InvestigationEvent.EventType.NOTE, message="Original note",
        )
        self.client.force_authenticate(self.owner)
        update = self.client.patch(f"/api/investigation-events/{event.pk}/", {"message":"Changed"}, format="json")
        delete = self.client.delete(f"/api/investigation-events/{event.pk}/")
        self.assertEqual(update.status_code, 405)
        self.assertEqual(delete.status_code, 405)
        event.refresh_from_db()
        self.assertEqual(event.message, "Original note")



class CrossDatasetEvaluationApiTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="cross-owner", password="test-password-123")
        self.other = User.objects.create_user(username="cross-other", password="test-password-123")
        analyst, _ = Group.objects.get_or_create(name="Security Analyst")
        self.owner.groups.add(analyst)
        self.other.groups.add(analyst)
        Subscription.objects.create(
            user=self.owner,
            plan_code="researcher_monthly",
            status=Subscription.Status.ACTIVE,
            starts_at=timezone.now(),
            expires_at=timezone.now() + timedelta(days=30),
        )
        self.source = self.make_dataset(self.owner, "Source", "source.csv")
        self.target = self.make_dataset(self.owner, "Target", "target.csv")

    def make_dataset(self, owner, name, filename, target_column="label"):
        csv_bytes = b"duration,label\n1,BENIGN\n2,DoS\n3,BENIGN\n4,DoS\n5,BENIGN\n6,DoS\n"
        return DatasetRecord.objects.create(
            name=name,
            source="test",
            file_name=filename,
            source_file=SimpleUploadedFile(filename, csv_bytes, content_type="text/csv"),
            sha256="a" * 64,
            row_count=6,
            feature_count=1,
            target_column=target_column,
            validation_report={
                "columns": ["duration", "label"],
                "class_distribution": {"BENIGN": 3, "DoS": 3},
                "basic_checks_passed": True,
            },
            status=DatasetRecord.Status.APPROVED,
            created_by=owner,
        )

    def config(self):
        return {
            "benign_label": "BENIGN",
            "feature_decisions": {},
            "provenance": {
                "dataset_version": "source-test-v1",
                "source_url": "https://example.org/source",
                "licence": "Test-only fixture; no licence claim",
                "download_date": "2026-12-10",
            },
            "target_provenance": {
                "dataset_version": "target-test-v1",
                "source_url": "https://example.org/target",
                "licence": "Test-only fixture; no licence claim",
                "download_date": "2026-12-10",
            },
        }

    def test_owner_can_queue_cross_dataset_evaluation(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/cross-dataset-evaluations/", {
            "source_dataset": str(self.source.pk),
            "target_dataset": str(self.target.pk),
            "model_version": "sentinelai-baseline-v1",
            "configuration": self.config(),
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        evaluation = CrossDatasetEvaluation.objects.get(pk=response.data["id"])
        self.assertEqual(evaluation.status, CrossDatasetEvaluation.Status.QUEUED)
        self.assertEqual(evaluation.created_by, self.owner)
        self.assertEqual(evaluation.configuration["target_provenance"]["dataset_version"], "target-test-v1")

    def test_user_cannot_evaluate_another_users_datasets(self):
        foreign_source = self.make_dataset(self.other, "Foreign source", "foreign-source.csv")
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/cross-dataset-evaluations/", {
            "source_dataset": str(foreign_source.pk),
            "target_dataset": str(self.target.pk),
            "model_version": "sentinelai-baseline-v1",
            "configuration": self.config(),
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("research project", str(response.data))

    def test_same_dataset_cannot_be_source_and_target(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/cross-dataset-evaluations/", {
            "source_dataset": str(self.source.pk),
            "target_dataset": str(self.source.pk),
            "model_version": "sentinelai-baseline-v1",
            "configuration": self.config(),
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("different datasets", str(response.data))


    def test_free_user_cannot_queue_paid_cross_dataset_evaluation(self):
        free_source = self.make_dataset(self.other, "Free source", "free-source.csv")
        free_target = self.make_dataset(self.other, "Free target", "free-target.csv")
        self.client.force_authenticate(self.other)
        response = self.client.post("/api/cross-dataset-evaluations/", {
            "source_dataset": str(free_source.pk),
            "target_dataset": str(free_target.pk),
            "model_version": "sentinelai-baseline-v1",
            "configuration": self.config(),
        }, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertIn("active Researcher subscription", str(response.data))

    def test_expired_researcher_subscription_cannot_queue_evaluation(self):
        subscription = Subscription.objects.get(user=self.owner)
        subscription.expires_at = timezone.now() - timedelta(seconds=1)
        subscription.save(update_fields=["expires_at"])
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/cross-dataset-evaluations/", {
            "source_dataset": str(self.source.pk),
            "target_dataset": str(self.target.pk),
            "model_version": "sentinelai-baseline-v1",
            "configuration": self.config(),
        }, format="json")
        self.assertEqual(response.status_code, 403)

    def test_target_column_must_match_exactly(self):
        mismatched = self.make_dataset(
            self.owner, "Mismatched target", "mismatch.csv", target_column="class"
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/cross-dataset-evaluations/", {
            "source_dataset": str(self.source.pk),
            "target_dataset": str(mismatched.pk),
            "model_version": "sentinelai-baseline-v1",
            "configuration": self.config(),
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("same exact target-column name", str(response.data))


    def test_worker_command_is_registered_and_handles_empty_queue(self):
        from io import StringIO
        output = StringIO()
        call_command("process_cross_dataset_evaluations", max_evaluations=1, stdout=output)
        self.assertIn("No queued cross-dataset evaluations", output.getvalue())



class CaseManagementTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="case-owner", password="test-password-123")
        self.other = User.objects.create_user(username="case-other", password="test-password-123")
        analyst, _ = Group.objects.get_or_create(name="Security Analyst")
        self.owner.groups.add(analyst)
        self.other.groups.add(analyst)
        dataset = DatasetRecord.objects.create(
            name="Case dataset", source="test", file_name="case.csv",
            created_by=self.owner, status=DatasetRecord.Status.APPROVED,
        )
        run = DetectionRun.objects.create(
            dataset=dataset, model_version="sentinelai-baseline-v1", created_by=self.owner,
        )
        self.alert_one = Alert.objects.create(
            detection_run=run, record_reference=1, predicted_label="DoS",
            severity=Alert.Severity.HIGH, confidence="0.910000",
        )
        self.alert_two = Alert.objects.create(
            detection_run=run, record_reference=2, predicted_label="Scan",
            severity=Alert.Severity.MEDIUM, confidence="0.810000",
        )

    def test_case_can_link_multiple_alerts_and_records_timeline(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/cases/", {
            "title": "Coordinated suspicious activity",
            "description": "Review related model-generated records.",
            "priority": "high",
            "alerts": [str(self.alert_one.pk), str(self.alert_two.pk)],
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        case = SecurityCase.objects.get(pk=response.data["id"])
        self.assertEqual(case.alerts.count(), 2)
        self.assertEqual(CaseEvent.objects.filter(case=case, event_type=CaseEvent.EventType.CREATED).count(), 1)
        self.assertTrue(UserNotification.objects.filter(user=self.owner, category=UserNotification.Category.CASE).exists())

        update = self.client.patch(
            f"/api/cases/{case.pk}/", {"status": SecurityCase.Status.INVESTIGATING},
            format="json",
        )
        self.assertEqual(update.status_code, 200)
        self.assertTrue(CaseEvent.objects.filter(
            case=case, event_type=CaseEvent.EventType.STATUS_CHANGED
        ).exists())

    def test_case_patch_cannot_move_project_away_from_existing_alerts(self):
        from .workspace_models import ResearchProject
        first = ResearchProject.objects.create(
            owner=self.owner, title="First project", slug="first-project"
        )
        second = ResearchProject.objects.create(
            owner=self.owner, title="Second project", slug="second-project"
        )
        dataset = self.alert_one.detection_run.dataset
        dataset.project = first
        dataset.save(update_fields=["project"])
        case = SecurityCase.objects.create(
            title="Scoped case", created_by=self.owner, project=first
        )
        case.alerts.add(self.alert_one)
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f"/api/cases/{case.pk}/", {"project": str(second.pk)}, format="json"
        )
        self.assertEqual(response.status_code, 400, response.data)
        case.refresh_from_db()
        self.assertEqual(case.project_id, first.pk)
        self.assertTrue(case.alerts.filter(pk=self.alert_one.pk).exists())

    def test_case_owner_cannot_assign_case_to_another_user(self):
        case = SecurityCase.objects.create(title="Assignment boundary", created_by=self.owner)
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f"/api/cases/{case.pk}/", {"assigned_to": self.other.pk}, format="json"
        )
        self.assertEqual(response.status_code, 400, response.data)
        case.refresh_from_db()
        self.assertIsNone(case.assigned_to_id)

    def test_case_owner_can_add_append_only_note(self):
        case = SecurityCase.objects.create(
            title="Timeline test", created_by=self.owner
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/case-events/", {
            "case": str(case.pk), "message": "Reviewed the alert evidence.",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["event_type"], CaseEvent.EventType.NOTE)
        self.assertEqual(CaseEvent.objects.filter(case=case).count(), 1)

    def test_other_user_cannot_read_or_attach_to_case(self):
        case = SecurityCase.objects.create(title="Private case", created_by=self.owner)
        self.client.force_authenticate(self.other)
        listing = self.client.get("/api/cases/")
        listed = listing.data.get("results", listing.data) if isinstance(listing.data, dict) else listing.data
        self.assertEqual(len(listed), 0)
        upload = SimpleUploadedFile("evidence.pdf", b"%PDF-1.4 test", content_type="application/pdf")
        response = self.client.post("/api/case-evidence/", {
            "case": str(case.pk), "file": upload, "description": "Unauthorised attachment",
        }, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(EvidenceAttachment.objects.count(), 0)

    def test_outcome_and_resolution_changes_are_recorded_in_case_timeline(self):
        case = SecurityCase.objects.create(title="Outcome review", created_by=self.owner)
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f"/api/cases/{case.pk}/",
            {"outcome": SecurityCase.Outcome.FALSE_POSITIVE, "resolution_notes": "Validated as benign activity."},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        case.refresh_from_db()
        self.assertEqual(case.outcome, SecurityCase.Outcome.FALSE_POSITIVE)
        self.assertEqual(case.resolution_notes, "Validated as benign activity.")
        self.assertTrue(CaseEvent.objects.filter(case=case, event_type=CaseEvent.EventType.OUTCOME_CHANGED).exists())
        self.assertTrue(CaseEvent.objects.filter(case=case, event_type=CaseEvent.EventType.RESOLUTION_UPDATED).exists())

    def test_assigned_analyst_can_access_case_and_append_timeline_note(self):
        case = SecurityCase.objects.create(
            title="Assigned review", created_by=self.owner, assigned_to=self.other
        )
        self.client.force_authenticate(self.other)
        listing = self.client.get("/api/cases/")
        records = listing.data.get("results", listing.data) if isinstance(listing.data, dict) else listing.data
        self.assertTrue(any(str(item["id"]) == str(case.pk) for item in records))
        response = self.client.post("/api/case-events/", {
            "case": str(case.pk), "message": "Assigned analyst reviewed the case.",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(CaseEvent.objects.filter(case=case, actor=self.other).exists())

    def test_evidence_without_scanner_stays_quarantined(self):
        case = SecurityCase.objects.create(title="Unscanned evidence", created_by=self.owner)
        self.client.force_authenticate(self.owner)
        upload = SimpleUploadedFile("evidence.pdf", b"%PDF-1.4 pending scan", content_type="application/pdf")
        with patch("api.views.scan_evidence_file", return_value=("pending", "", "No ClamAV scanner is configured.")):
            response = self.client.post("/api/case-evidence/", {
                "case": str(case.pk), "file": upload,
            }, format="multipart")
        self.assertEqual(response.status_code, 201, response.data)
        evidence = EvidenceAttachment.objects.get(pk=response.data["id"])
        self.assertEqual(evidence.scan_status, EvidenceAttachment.ScanStatus.PENDING)
        download = self.client.get(response.data["download_url"])
        self.assertEqual(download.status_code, 423)
        self.assertEqual(download.data["scan_status"], EvidenceAttachment.ScanStatus.PENDING)

    def test_malware_detected_evidence_cannot_be_downloaded(self):
        case = SecurityCase.objects.create(title="Malware evidence", created_by=self.owner)
        self.client.force_authenticate(self.owner)
        upload = SimpleUploadedFile("evidence.pdf", b"%PDF-1.4 infected fixture", content_type="application/pdf")
        with patch("api.views.scan_evidence_file", return_value=("infected", "ClamAV-test", "Eicar-Test-Signature FOUND")):
            response = self.client.post("/api/case-evidence/", {
                "case": str(case.pk), "file": upload,
            }, format="multipart")
        self.assertEqual(response.status_code, 201, response.data)
        evidence = EvidenceAttachment.objects.get(pk=response.data["id"])
        self.assertEqual(evidence.scan_status, EvidenceAttachment.ScanStatus.INFECTED)
        self.assertEqual(self.client.get(response.data["download_url"]).status_code, 423)

    def test_evidence_retention_is_dry_run_first_and_respects_legal_hold(self):
        from io import StringIO
        from datetime import timedelta
        from django.utils import timezone
        from .models import AuditEvent

        case = SecurityCase.objects.create(title="Retention case", created_by=self.owner)
        expired = timezone.localdate() - timedelta(days=1)
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            evidence = EvidenceAttachment.objects.create(
                case=case, uploaded_by=self.owner,
                file=SimpleUploadedFile("expired.pdf", b"%PDF-1.4 expired fixture"),
                file_name="expired.pdf", content_type="application/pdf", file_size=25,
                sha256="a" * 64, scan_status=EvidenceAttachment.ScanStatus.CLEAN,
                retention_until=expired,
            )
            held = EvidenceAttachment.objects.create(
                case=case, uploaded_by=self.owner,
                file=SimpleUploadedFile("held.pdf", b"%PDF-1.4 legal hold fixture"),
                file_name="held.pdf", content_type="application/pdf", file_size=27,
                sha256="b" * 64, scan_status=EvidenceAttachment.ScanStatus.CLEAN,
                retention_until=expired, legal_hold=True,
            )
            original_path = evidence.file.name
            dry_run = StringIO()
            call_command("purge_expired_evidence", stdout=dry_run)
            evidence.refresh_from_db()
            self.assertIn("DRY RUN", dry_run.getvalue())
            self.assertTrue(evidence.file.storage.exists(original_path))
            self.assertIsNone(evidence.purged_at)

            call_command("purge_expired_evidence", execute=True, stdout=StringIO())
            evidence.refresh_from_db()
            held.refresh_from_db()
            self.assertIsNotNone(evidence.purged_at)
            self.assertFalse(evidence.file)
            self.assertFalse(evidence.file.storage.exists(original_path))
            self.assertTrue(held.file)
            self.assertIsNone(held.purged_at)
            self.assertTrue(AuditEvent.objects.filter(
                entity_type="EvidenceAttachment", entity_id=str(evidence.pk)
            ).exists())

    def test_evidence_is_private_downloaded_through_authorised_endpoint(self):
        case = SecurityCase.objects.create(title="Evidence case", created_by=self.owner)
        self.client.force_authenticate(self.owner)
        upload = SimpleUploadedFile(
            "evidence.pdf", b"%PDF-1.4 private evidence fixture",
            content_type="application/pdf",
        )
        with patch("api.views.scan_evidence_file", return_value=("clean", "ClamAV-test", "ClamAV scan passed.")):
            response = self.client.post("/api/case-evidence/", {
                "case": str(case.pk), "file": upload, "description": "Approved test fixture",
            }, format="multipart")
        self.assertEqual(response.status_code, 201, response.data)
        evidence = EvidenceAttachment.objects.get(pk=response.data["id"])
        self.assertEqual(evidence.file_name, "evidence.pdf")
        self.assertEqual(len(evidence.sha256), 64)
        self.assertEqual(evidence.scan_status, EvidenceAttachment.ScanStatus.CLEAN)
        self.assertEqual(response.data["scan_status"], EvidenceAttachment.ScanStatus.CLEAN)
        self.assertNotIn("file", response.data)
        self.assertEqual(response.data["download_url"], f"/api/case-evidence/{evidence.pk}/download/")

        download = self.client.get(response.data["download_url"])
        self.assertEqual(download.status_code, 200)
        self.assertEqual(b"".join(download.streaming_content), b"%PDF-1.4 private evidence fixture")
        self.assertEqual(download["X-Content-Type-Options"], "nosniff")
        self.assertEqual(download["Cache-Control"], "private, no-store")

        self.client.force_authenticate(self.other)
        denied = self.client.get(f"/api/case-evidence/{evidence.pk}/download/")
        self.assertEqual(denied.status_code, 404)



class UserSessionManagementTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="session-owner", password="test-password-123")
        self.other = User.objects.create_user(username="session-other", password="test-password-123")

    def test_user_can_list_and_revoke_another_own_session(self):
        self.assertTrue(self.client.login(username="session-owner", password="test-password-123"))
        second_client = APIClient()
        self.assertTrue(second_client.login(username="session-owner", password="test-password-123"))

        response = self.client.get("/api/auth/sessions/")
        self.assertEqual(response.status_code, 200)
        sessions = response.data["sessions"]
        self.assertEqual(len(sessions), 2)
        self.assertTrue(any(item["is_current"] for item in sessions))
        self.assertTrue(all(len(item["id"]) == 64 for item in sessions))
        self.assertNotIn(self.client.session.session_key, [item["id"] for item in sessions])

        other_session = next(item for item in sessions if not item["is_current"])
        revoked = self.client.delete(f"/api/auth/sessions/{other_session['id']}/")
        self.assertEqual(revoked.status_code, 204)
        self.assertFalse(second_client.get("/api/auth/session/").data["authenticated"])
        self.assertEqual(self.client.get("/api/auth/session/").data["authenticated"], True)

    def test_user_cannot_revoke_another_accounts_session(self):
        self.assertTrue(self.client.login(username="session-owner", password="test-password-123"))
        other_client = APIClient()
        self.assertTrue(other_client.login(username="session-other", password="test-password-123"))
        owner_session = self.client.get("/api/auth/sessions/").data["sessions"][0]
        denied = other_client.delete(f"/api/auth/sessions/{owner_session['id']}/")
        self.assertEqual(denied.status_code, 404)
        self.assertTrue(self.client.get("/api/auth/session/").data["authenticated"])



class UserNotificationTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="notice-owner", password="test-password-123")
        self.other = User.objects.create_user(username="notice-other", password="test-password-123")
        self.notification = UserNotification.objects.create(
            user=self.owner,
            category=UserNotification.Category.SYSTEM,
            title="Worker update",
            message="A research worker completed a task.",
        )

    def test_notifications_are_owner_scoped_and_can_be_marked_read(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get("/api/notifications/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        updated = self.client.patch(
            f"/api/notifications/{self.notification.pk}/",
            {"is_read": True}, format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.notification.refresh_from_db()
        self.assertTrue(self.notification.is_read)
        self.assertIsNotNone(self.notification.read_at)

    def test_other_user_cannot_read_or_change_notification(self):
        self.client.force_authenticate(self.other)
        response = self.client.get("/api/notifications/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)
        update = self.client.patch(
            f"/api/notifications/{self.notification.pk}/",
            {"is_read": True}, format="json",
        )
        self.assertEqual(update.status_code, 404)
        self.notification.refresh_from_db()
        self.assertFalse(self.notification.is_read)



class NumericFeatureRedundancyAuditTests(TestCase):
    def test_audit_reports_high_numeric_feature_correlation_without_removing_columns(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "numeric-correlation.csv"
            rows = ["bytes_in,bytes_out,label"]
            rows.extend(
                f"{value},{value * 3},{'BENIGN' if value % 2 == 0 else 'DoS'}"
                for value in range(1, 121)
            )
            path.write_text("\n".join(rows) + "\n", encoding="utf-8")
            result = audit_research_csv(path, target_column="label")

        redundancy = result["numeric_feature_redundancy"]
        self.assertEqual(redundancy["method"], "pearson")
        self.assertEqual(redundancy["sample_size"], 120)
        self.assertGreaterEqual(redundancy["high_correlation_pair_count"], 1)
        self.assertTrue(any(
            item["left_column"] == "bytes_in" and item["right_column"] == "bytes_out"
            for item in redundancy["high_correlation_pairs"]
        ))
        self.assertIn("numeric_feature_redundancy", result)
