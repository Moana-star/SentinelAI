from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .views import classify_live_event
from .models import LiveTelemetryEvent, LiveThreatFinding, LiveThreatInvestigation, NetworkSensor


User = get_user_model()


class LiveThreatWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="live-analyst", password="test-password-123")
        group, _ = Group.objects.get_or_create(name="Security Analyst")
        self.user.groups.add(group)
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.sensor = NetworkSensor.objects.create(
            owner=self.user, name="Test Suricata sensor", token_sha256="a" * 64
        )
        self.event = LiveTelemetryEvent.objects.create(
            sensor=self.sensor, event_id="eve-0001",
            observed_at=timezone.now(), event_type="alert",
            source_ip="192.0.2.10", destination_ip="198.51.100.20",
            source_port=51515, destination_port=443, protocol="TCP",
            payload={"alert": {"signature": "ET SCAN Suspicious inbound connection",
                               "signature_id": "2031234", "category": "Attempted Information Leak",
                               "severity": 2}},
        )

    def test_explicit_sensor_alert_becomes_explained_finding_and_investigation(self):
        finding, created = classify_live_event(self.event)
        self.assertTrue(created)
        self.assertEqual(finding.severity, "high")
        self.assertEqual(finding.explanation["source"], "authorised_sensor_suricata_alert")
        self.assertIn("not a calibrated ML probability", finding.explanation["explanation"])

        listing = self.client.get("/api/live-findings/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.data[0]["id"], str(finding.pk))

        opened = self.client.post("/api/live-findings/", {
            "finding": str(finding.pk),
            "notes": "Review the IDS signature and validate the source host with the network owner.",
        }, format="json")
        self.assertEqual(opened.status_code, 201, opened.data)
        investigation = LiveThreatInvestigation.objects.get(finding=finding)
        self.assertEqual(investigation.assigned_to, self.user)
        refreshed_findings = self.client.get("/api/live-findings/")
        self.assertEqual(refreshed_findings.data[0]["investigation"]["id"], str(investigation.pk))
        finding.refresh_from_db()
        self.assertEqual(finding.status, LiveThreatFinding.Status.INVESTIGATING)

        updated = self.client.patch(
            f"/api/live-investigations/{investigation.pk}/",
            {"outcome": "true_positive", "notes": "Confirmed by analyst review.",
             "evidence": [{"type": "sensor_event", "event_id": "eve-0001"}]},
            format="json",
        )
        self.assertEqual(updated.status_code, 200, updated.data)
        investigation.refresh_from_db()
        finding.refresh_from_db()
        self.assertEqual(investigation.outcome, "true_positive")
        self.assertEqual(len(investigation.evidence), 1)
        self.assertEqual(finding.status, LiveThreatFinding.Status.RESOLVED)

    def test_analyst_can_register_sensor_and_token_is_stored_hashed(self):
        response = self.client.post("/api/sensors/", {"name": "Branch office sensor"}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data["sensor_token"])
        sensor = NetworkSensor.objects.get(pk=response.data["id"])
        self.assertNotEqual(sensor.token_sha256, response.data["sensor_token"])
        self.assertEqual(len(sensor.token_sha256), 64)
        listing = self.client.get("/api/sensors/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.data), 2)  # setup sensor plus the newly registered sensor

    def test_sensor_token_can_be_revoked_and_then_rejects_ingestion(self):
        response = self.client.patch(
            f"/api/sensors/{self.sensor.pk}/",
            {"active": False},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.sensor.refresh_from_db()
        self.assertFalse(self.sensor.active)

    def test_ordinary_flow_is_not_mislabelled_as_a_threat(self):
        self.event.event_type = "flow"
        self.event.payload = {"bytes_toserver": 1200, "bytes_toclient": 800}
        self.event.save()
        self.assertIsNone(classify_live_event(self.event))
        self.assertFalse(LiveThreatFinding.objects.filter(event=self.event).exists())

    def test_flow_with_alert_looking_payload_is_still_not_a_finding(self):
        self.event.event_type = "flow"
        self.event.payload = {"alert": {"signature": "forged flow metadata", "signature_id": "999"}}
        self.event.save()
        self.assertIsNone(classify_live_event(self.event))
        self.assertFalse(LiveThreatFinding.objects.filter(event=self.event).exists())

    def test_alert_without_suricata_signature_is_not_a_finding(self):
        self.event.event_type = "alert"
        self.event.payload = {"alert": {"category": "untrusted metadata"}}
        self.event.save()
        self.assertIsNone(classify_live_event(self.event))
        self.assertFalse(LiveThreatFinding.objects.filter(event=self.event).exists())
