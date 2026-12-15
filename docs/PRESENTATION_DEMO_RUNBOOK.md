# SentinelAI presentation and acceptance runbook

**Application:** https://sentinelai-naom6083-2980.vercel.app  
**Repository:** https://github.com/Moana-star/SentinelAI  
**Last checked:** 15 December 2026

## What SentinelAI demonstrates

SentinelAI is an explainable network-intrusion research and analyst-review platform. It has two distinct evidence paths:

1. **Offline labelled-flow research:** a dataset is uploaded, structurally validated, reviewed for provenance/features/leakage, explicitly approved by an authorised reviewer, processed by the separate ML worker, and evaluated on held-out data. Model explanations and benchmark alerts are tied to that experiment.
2. **Optional Suricata telemetry:** a registered sensor forwards Suricata EVE flow and alert records over HTTPS. Flows are stored as telemetry. Only a structurally valid EVE `alert` record with a signature or signature ID becomes a live sensor finding. An analyst can open an investigation, attach evidence references, record an outcome, and leave an audit trail.

These are different pipelines. A Suricata signature alert is not an ML prediction; a benchmark model alert is not a live network alert.

## Claims we can safely make

- The hosted frontend and Django API health endpoint are reachable.
- The production health endpoint currently reports PostgreSQL connected.
- The production health endpoint currently reports the background worker as `not_verified`; do not describe it as online until a recent persisted heartbeat is visible.
- A production Vercel deployment for main commit `fa9ab7bf134457cbd4d6d0fc7192717b0909f2a1` reached READY on 15 December 2026.
- GitHub Actions run [49492606788](https://github.com/Moana-star/SentinelAI/actions/runs/49492606788) passed for that deployed commit.
- The code and CI tests cover sensor registration, hashed token storage, ingestion, deduplication, strict alert classification, finding explanations, investigation creation/update, outcomes, and sensor revocation.
- Earlier CI runs also cover the offline ML pipeline, data validation, leakage diagnostics, and explainability tests.

## Claims that still require live acceptance

- A real Suricata process has connected to the production sensor endpoint.
- A real Suricata EVE event has been accepted by the production API and persisted.
- A production live finding has been opened and resolved through the browser.
- The production ML worker has checked in recently and processed a real approved benchmark job.
- Production private evidence upload/download, malware scanning, external threat-intelligence lookup, email delivery, and payment settlement have passed live acceptance.

Do not replace these with fabricated dashboard counters, screenshots of tests presented as production events, or synthetic model metrics.

## Presentation flow (8–10 minutes)

### 1. Problem and architecture (1 minute)
Explain that security teams need traceable network evidence and understandable model outputs. Show the two pipelines above and emphasise that SentinelAI does not block traffic.

### 2. Secure workspace (1 minute)
Sign in using the controlled demo account. Show role-protected access and the current workspace. Never display sensor tokens, passwords, database URLs, or provider secrets.

### 3. Dataset governance (2 minutes)
Open Datasets and Dataset Research Audit. Explain the distinction between structural validation and research approval. Show provenance, checksum, label distribution, duplicate/leakage diagnostics, and human feature decisions. State the exact approval state shown in the live application; do not imply an unapproved dataset was trained.

### 4. Model evaluation and explainability (2 minutes)
Open Detection runs, Model evaluation, Model comparison, and Explainability. Only present measured metrics from a completed, approved run, with its dataset/version, split protocol, threshold, and test partition. If there is no completed real benchmark run, present the workflow and test evidence as software verification, not model performance.

### 5. Sensor operations and alert triage (2 minutes)
Open Network sensors and Live sensor findings. Show sensor name/status without revealing the token. For a live demonstration, use an authorised isolated lab sensor running Suricata and show the forwarder's accepted-event response, the resulting finding's original signature and event metadata, and the investigation/outcome audit entries.

### 6. Health, limitations and roadmap (1–2 minutes)
Show System health. Explain the actual worker heartbeat status. State the current limits: optional Suricata integration, no automatic blocking, no claim of continuous SOC monitoring, and no ML inference on every live flow.

## Live Suricata acceptance checklist

Run only on a network/device you own or are explicitly authorised to monitor.

1. Revoke any token that has been exposed in chat, screenshots, terminal recordings, or source control. Register a fresh sensor and store its one-time token in a protected environment variable on the sensor host.
2. Confirm the API base URL is the production alias above and the forwarder is running on the authorised Linux host—not on Vercel.
3. Confirm Suricata is writing EVE JSON to the configured path and that new records are appearing.
4. Start the forwarder with `--follow`; generate a benign, controlled test alert using a dedicated local Suricata test rule in an isolated lab.
5. Confirm the API response reports an accepted event (not merely a successful HTTP connection).
6. Confirm the sensor's Last seen field updates and a live finding appears with the original signature, rule ID, timestamp, and source/destination metadata.
7. Open an investigation, record analyst notes and a test evidence reference, then set an explicit outcome.
8. Confirm the finding status and audit trail update. Repeat a duplicate event check and confirm it is deduplicated.
9. Revoke the test sensor after the demonstration if it is no longer required.

Never paste a sensor token into chat, a presentation slide, a public issue, or a recorded terminal session.

## Hosted controlled Suricata acceptance (no personal Linux host required)

The repository includes a manual GitHub Actions workflow at `.github/workflows/sentinelai-suricata-acceptance.yml`. It installs Suricata on an isolated GitHub-hosted runner, creates a harmless synthetic HTTP PCAP, runs a dedicated local Suricata test signature, and forwards the resulting genuine Suricata EVE records to the production API.

This proves the Suricata parser/rule → EVE JSON → forwarder → production HTTPS ingestion path. The PCAP is synthetic and benign; this is a controlled integration test, not a real-world attack, a live packet capture, or proof of continuous monitoring.

Before running it:

1. In Network sensors, revoke the token exposed in the earlier chat and register a replacement sensor.
2. In the GitHub repository, open **Settings → Secrets and variables → Actions → New repository secret**.
3. Set the secret name to `SENTINELAI_SENSOR_TOKEN` and paste the replacement token directly into GitHub's secret field. Never put the value in a workflow file, issue, commit, screenshot, or chat.
4. Open **Actions → SentinelAI controlled Suricata production acceptance → Run workflow** and run it from `main`.
5. A successful run must show Suricata emitted the dedicated alert and the production API accepted newly created telemetry. Then sign in to SentinelAI, check the sensor's Last seen value, and inspect Live sensor findings.
6. Open the finding as an investigation, add analyst notes/evidence references, record an outcome, and confirm the audit trail.

The workflow does not require a token to be committed to the repository. GitHub masks configured secret values in logs, but the token should still be treated as sensitive.

## Forwarder command

From a trusted checkout of the repository on the authorised Linux sensor host:

```bash
export SENTINELAI_API_URL="https://sentinelai-naom6083-2980.vercel.app"
export SENTINELAI_SENSOR_TOKEN="SET_THIS_PRIVATELY_ON_THE_SENSOR_HOST"
python tools/sentinelai_suricata_forwarder.py /var/log/suricata/eve.json --follow
```

Use a secret manager or protected service environment for the token. Avoid putting the literal token in shell history.

## Evidence to capture for the presentation

- Production application URL and deployment READY state for the exact commit.
- GitHub Actions success page for the deployed commit.
- API health response, with secrets omitted.
- Dataset provenance, validation/audit report, approval state, and any completed run manifest.
- Worker heartbeat only if the endpoint reports a recent verified heartbeat.
- Sensor registration/status with token redacted.
- Forwarder response showing accepted/duplicate/rejected counts, with token redacted.
- Live finding details, linked investigation, recorded outcome, and audit entries.
- A short screen recording with credentials and tokens hidden.

## Current acceptance status at last check

| Area | Status |
|---|---|
| Production frontend | READY |
| API health | Reachable |
| PostgreSQL | Connected |
| GitHub Actions for deployed commit | Passed |
| ML worker heartbeat | Not verified |
| Sensor registered | Yes, in the workspace; replace exposed token before use |
| Production sensor telemetry | Not yet verified |
| Production live finding and case | Not yet verified |
| Real approved benchmark model run | Must be checked in the live workspace before claiming |
| Production evidence/security integrations | Require separate live acceptance |

This runbook is a truthful presentation guide, not a declaration that every acceptance item has passed.
