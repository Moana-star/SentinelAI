import hashlib

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import LiveTelemetryEvent, NetworkSensor


class LiveTelemetryIngestionTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="sensor-owner", password="test-password-123")
        self.token = "test-only-sensor-token-never-use-in-production"
        self.sensor = NetworkSensor.objects.create(
            owner=self.user,
            name="CI test sensor",
            token_sha256=hashlib.sha256(self.token.encode()).hexdigest(),
        )
        self.client = APIClient()
        self.event = {
            "event_id": "flow-100:2026-12-10T10:00:00Z",
            "observed_at": "2026-12-10T10:00:00Z",
            "source_ip": "192.0.2.10",
            "destination_ip": "198.51.100.20",
            "source_port": 54321,
            "destination_port": 443,
            "protocol": "TCP",
            "payload": {"sensor_type": "test"},
        }

    def test_rejects_missing_or_invalid_sensor_token(self):
        response = self.client.post("/api/sensors/ingest/", {"events": [self.event]}, format="json")
        self.assertEqual(response.status_code, 401)
        response = self.client.post(
            "/api/sensors/ingest/", {"events": [self.event]}, format="json",
            HTTP_X_SENTINEL_SENSOR_TOKEN="wrong-token",
        )
        self.assertEqual(response.status_code, 401)

    def test_accepts_event_and_deduplicates_retries(self):
        headers = {"HTTP_X_SENTINEL_SENSOR_TOKEN": self.token}
        first = self.client.post("/api/sensors/ingest/", {"events": [self.event]}, format="json", **headers)
        second = self.client.post("/api/sensors/ingest/", {"events": [self.event]}, format="json", **headers)
        self.assertEqual(first.status_code, 202, first.data)
        self.assertEqual(first.data["accepted"], 1)
        self.assertEqual(second.status_code, 202, second.data)
        self.assertEqual(second.data["duplicates"], 1)
        self.assertEqual(LiveTelemetryEvent.objects.filter(sensor=self.sensor).count(), 1)

    def test_rejects_batches_over_limit(self):
        response = self.client.post(
            "/api/sensors/ingest/", {"events": [self.event] * 201}, format="json",
            HTTP_X_SENTINEL_SENSOR_TOKEN=self.token,
        )
        self.assertEqual(response.status_code, 400)
