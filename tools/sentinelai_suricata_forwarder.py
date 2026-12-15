#!/usr/bin/env python3
"""Forward Suricata EVE flow events to SentinelAI over HTTPS.

Environment:
  SENTINELAI_API_URL=https://your-domain.example
  SENTINELAI_SENSOR_TOKEN=<one-time token from register_network_sensor>

Usage:
  python tools/sentinelai_suricata_forwarder.py /var/log/suricata/eve.json
"""
import argparse
import hashlib
import json
import os
import time
import urllib.request

API = os.environ.get("SENTINELAI_API_URL", "").rstrip("/") + "/api/sensors/ingest/"
TOKEN = os.environ.get("SENTINELAI_SENSOR_TOKEN", "")
BATCH_SIZE = 100


def send(events):
    body = json.dumps({"events": events}, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(
        API,
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-Sentinel-Sensor-Token": TOKEN,
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        result = json.loads(response.read().decode("utf-8"))
        print(json.dumps(result), flush=True)


def convert(record):
    event_type = record.get("event_type")
    if event_type not in {"flow", "alert"}:
        return None
    timestamp = record.get("timestamp")
    if not timestamp:
        return None
    flow = record.get("flow") or {}
    alert = record.get("alert") or {}
    if event_type == "alert" and not isinstance(alert, dict):
        return None
    event_id = hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "event_id": event_id,
        "observed_at": timestamp,
        "event_type": "alert" if event_type == "alert" else "network_flow",
        "source_ip": record.get("src_ip"),
        "destination_ip": record.get("dest_ip"),
        "source_port": record.get("src_port"),
        "destination_port": record.get("dest_port"),
        "protocol": record.get("proto", ""),
        "payload": {
            "app_proto": record.get("app_proto"),
            "flow": flow,
            "alert": alert if event_type == "alert" else {},
            "sensor_type": "suricata_eve",
        },
    }

def main(path, follow=False):
    if not API.startswith("https://") or not TOKEN:
        raise SystemExit("Set HTTPS SENTINELAI_API_URL and SENTINELAI_SENSOR_TOKEN.")
    batch = []
    last_flush = time.monotonic()
    with open(path, "r", encoding="utf-8") as source:
        if follow:
            source.seek(0, os.SEEK_END)
        while True:
            line = source.readline()
            if not line:
                if not follow:
                    break
                if batch and time.monotonic() - last_flush >= 2:
                    send(batch)
                    batch = []
                    last_flush = time.monotonic()
                time.sleep(0.5)
                continue
            try:
                event = convert(json.loads(line))
            except (json.JSONDecodeError, TypeError):
                continue
            if event is None:
                continue
            batch.append(event)
            if len(batch) >= BATCH_SIZE:
                send(batch)
                batch = []
                last_flush = time.monotonic()
    if batch:
        send(batch)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Forward Suricata flow events to SentinelAI.")
    parser.add_argument("eve_json", help="Path to Suricata EVE JSON log.")
    parser.add_argument("--follow", action="store_true", help="Follow new log entries continuously.")
    arguments = parser.parse_args()
    main(arguments.eve_json, follow=arguments.follow)
