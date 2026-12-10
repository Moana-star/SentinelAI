# Live network telemetry integration

SentinelAI now exposes a bounded ingestion endpoint for **authorised, registered network sensors**. The first supported collector adapter reads Suricata EVE JSON flow events and forwards them over HTTPS.

## Architecture

```text
Authorised network / VM
  Suricata sensor -> EVE JSON -> forwarder
                                  |
                                  | HTTPS + per-sensor bearer token
                                  v
Vercel Django API -> Neon PostgreSQL (sensor + deduplicated flow events)
                                  |
                                  v
                     detection pipeline (separate worker)
```

The ingestion endpoint is `POST /api/sensors/ingest/`. It accepts at most 200 events per request, requires the `X-Sentinel-Sensor-Token` header, validates timestamps/IPs/ports, and deduplicates by sensor and event ID. Sensor tokens are stored only as SHA-256 hashes. A disabled sensor immediately loses ingestion access.

## Register a sensor

Run this management command from a trusted administrative environment connected to the production database. Do not run it in a public browser or expose the token in logs:

```bash
cd backend
python manage.py migrate
python manage.py register_network_sensor --owner <sentinelai-username> --name "Office Suricata"
```

The command prints the bearer token once. Store it as `SENTINELAI_SENSOR_TOKEN` on the sensor host. If it is lost, disable the old sensor and register a replacement; do not store plaintext tokens in the database.

## Suricata forwarder

On a Linux host or VM where you are authorised to monitor traffic, configure Suricata EVE JSON output and install Python 3. Run:

```bash
export SENTINELAI_API_URL="https://<your-production-host>"
export SENTINELAI_SENSOR_TOKEN="<registered-one-time-token>"
python tools/sentinelai_suricata_forwarder.py /var/log/suricata/eve.json --follow
```

With `--follow`, the forwarder tails new EVE log entries and sends flow records in batches of 100 (or flushes a partial batch after two seconds). Without `--follow`, it forwards the existing file once and exits. Keep the token in a host secret manager or protected service environment, restrict file permissions, and run the process under a dedicated unprivileged account. Do not collect traffic from networks without explicit authorisation.

## Important processing boundary

This integration **ingests and persists live flow telemetry**. It does not yet run a validated streaming model against those events, generate live threat verdicts, open incidents automatically, or block traffic. The current ML worker remains a separate offline benchmark worker. A live inference worker, model/schema compatibility checks, event retention policy, sensor health monitoring, and production integration tests are required before describing the product as live threat detection.

Vercel handles the web/API request only. The sensor runs on an authorised Linux host/VM, and sustained inference must run in a persistent worker service or bounded queue worker outside Vercel Functions.
