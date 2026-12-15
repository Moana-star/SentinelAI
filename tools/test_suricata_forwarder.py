import unittest

from tools.sentinelai_suricata_forwarder import convert


class SuricataForwarderTests(unittest.TestCase):
    def test_alert_event_is_forwarded_with_signature_evidence(self):
        event = convert({
            "event_type": "alert",
            "timestamp": "2026-12-15T08:00:00.000000+0000",
            "flow_id": 1234,
            "src_ip": "192.0.2.10",
            "dest_ip": "198.51.100.20",
            "src_port": 51515,
            "dest_port": 443,
            "proto": "TCP",
            "alert": {"signature": "ET SCAN test", "signature_id": 2031234, "severity": 2},
        })
        self.assertIsNotNone(event)
        self.assertEqual(event["event_type"], "alert")
        self.assertEqual(event["payload"]["alert"]["signature_id"], 2031234)
        self.assertEqual(len(event["event_id"]), 64)

    def test_flow_event_remains_telemetry_not_an_alert(self):
        event = convert({
            "event_type": "flow", "timestamp": "2026-12-15T08:00:00.000000+0000",
            "flow_id": 1235, "src_ip": "192.0.2.10", "dest_ip": "198.51.100.20",
            "src_port": 50000, "dest_port": 443, "proto": "TCP",
            "flow": {"bytes_toserver": 1000, "bytes_toclient": 2000},
        })
        self.assertEqual(event["event_type"], "network_flow")
        self.assertEqual(event["payload"]["alert"], {})

    def test_non_flow_non_alert_event_is_ignored(self):
        self.assertIsNone(convert({"event_type": "dns", "timestamp": "2026-12-15T08:00:00Z"}))


if __name__ == "__main__":
    unittest.main()
