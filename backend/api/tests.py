from django.test import TestCase
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse


class HealthCheckTests(TestCase):
    def test_health_endpoint_returns_ok(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["service"], "SentinelAI API")


from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase
from .models import Alert, CrossDatasetEvaluation, DatasetRecord, DetectionRun, Investigation, InvestigationEvent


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
        self.assertIn("own workspace", str(response.data))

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
