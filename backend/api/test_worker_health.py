from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import WorkerHeartbeat


class WorkerHealthTests(TestCase):
    def setUp(self):
        self.health_url = reverse("health-check")

    def test_health_does_not_assume_worker_is_online_without_a_heartbeat(self):
        response = self.client.get(self.health_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["worker"]["status"], "not_verified")
        self.assertIsNone(response.json()["worker"]["last_heartbeat"])

    def test_recent_heartbeat_reports_worker_online_and_preserves_job_evidence(self):
        last_seen = timezone.now() - timedelta(minutes=4)
        last_job = timezone.now() - timedelta(hours=2)
        WorkerHeartbeat.objects.create(
            worker_name="research",
            last_seen_at=last_seen,
            last_successful_job_at=last_job,
            jobs_processed=3,
            last_run_id="run-123",
        )

        response = self.client.get(self.health_url)
        worker = response.json()["worker"]

        self.assertEqual(response.status_code, 200)
        self.assertEqual(worker["status"], "online")
        self.assertEqual(worker["jobs_processed"], 3)
        self.assertEqual(worker["last_run_id"], "run-123")
        self.assertEqual(worker["last_successful_job"], last_job.isoformat())

    def test_old_heartbeat_reports_worker_stale(self):
        old_heartbeat = timezone.now() - timedelta(minutes=45)
        WorkerHeartbeat.objects.create(
            worker_name="research",
            last_seen_at=old_heartbeat,
        )

        response = self.client.get(self.health_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["worker"]["status"], "stale")


    def test_recent_worker_checkin_with_a_failed_job_reports_degraded(self):
        last_seen = timezone.now() - timedelta(minutes=3)
        last_error = timezone.now() - timedelta(minutes=2)
        WorkerHeartbeat.objects.create(
            worker_name="research",
            last_seen_at=last_seen,
            last_error_at=last_error,
            last_error="RuntimeError: model execution failed",
        )

        response = self.client.get(self.health_url)
        worker = response.json()["worker"]

        self.assertEqual(response.status_code, 200)
        self.assertEqual(worker["status"], "degraded")
        self.assertEqual(worker["last_error_at"], last_error.isoformat())
        self.assertNotIn("last_error", worker)

    def test_worker_command_records_liveness_even_when_queue_is_empty(self):
        call_command("process_detection_runs", stdout=StringIO())

        heartbeat = WorkerHeartbeat.objects.get(worker_name="research")
        self.assertIsNotNone(heartbeat.last_seen_at)
        self.assertEqual(heartbeat.jobs_processed, 0)
        self.assertIsNone(heartbeat.last_successful_job_at)
