# SentinelAI System Architecture

## 1. Architectural overview

SentinelAI separates the analyst-facing interface, Django API, persisted workspace records, private object storage and asynchronous machine-learning research worker.

```text
React dashboard                         Authorised network
      │ HTTPS / JSON + session                 │
      ▼                                         ▼
Django REST API <──── HTTPS + sensor token ─ Suricata forwarder
      │                                         │
      └────────────────── Neon PostgreSQL ──────┘
                            users, datasets, runs,
                            alerts, investigations,
                            sensors, flow events, audit events
      │
      ├── authenticated upload/finalize/download
      │
      ▼
Private Vercel Blob
      │
      ▼
Bounded GitHub Actions worker (15-minute schedule)
      │
      ├── validate pending CSV
      └── process approved research run
              │
              ├── model evaluation
              ├── metrics and held-out predictions
              ├── bounded SHAP explanations
              └── private model artifact
```

## 2. Frontend

React provides the analyst-facing interface for overview, dataset upload/review, detection runs, alert triage, explanations, investigations, evaluation reports and audit history. The frontend communicates with Django through JSON API endpoints and must not contain database credentials, Blob write tokens or model secrets.

## 3. Backend and access control

Django REST Framework handles:
- CSRF-protected session authentication and server-side group-based role permissions;
- public registration with the least-privileged Research Evaluator role;
- private CSV upload, checksum, validation and dataset metadata;
- research approval/rejection gates;
- queued detection runs, alerts, investigations and registered network sensors;
- bounded live flow telemetry ingestion with per-sensor bearer tokens, idempotent event IDs and owner attribution;
- model metadata, evaluation reports and append-only audit events.

Dataset, run, alert and investigation queries are owner-scoped for ordinary research users. Administrators have separately authorised review access. Research Evaluators have read-only workspace access.

## 4. Asynchronous worker

Training and large evaluation jobs do not run inside ordinary HTTP requests. The Django API persists pending uploads and queued runs. A bounded GitHub Actions workflow, `.github/workflows/sentinelai-worker.yml`, runs every 15 minutes and can validate at most one pending dataset and process at most one approved run per invocation.

The worker requires the protected GitHub environment `SENTINELAI_DATABASE_URL` to contain `SENTINELAI_DATABASE_URL`, `DJANGO_SECRET_KEY` and `BLOB_READ_WRITE_TOKEN`. It is scheduled job execution, not a persistent daemon. A successful no-work run proves that the commands can connect and execute; it does not prove that a real dataset has completed processing.

The CICIDS2017 and UNSW-NB15 acquisition/benchmark workflows are separate research CI jobs. They do not automatically create approved production workspace datasets. Live sensor flow events are currently stored separately; a validated streaming inference worker and production end-to-end sensor test are still required before live detection is claimed.

## 5. Data storage and recovery

Neon PostgreSQL stores user accounts, dataset metadata, detection runs, alerts, investigations, model metadata and audit records. Private Vercel Blob stores uploaded source CSVs and model artifacts. The Django storage adapter deliberately does not expose public object URLs; application views must authorise access before serving files.

The encrypted PostgreSQL backup has passed a restore test into an isolated Neon branch. PostgreSQL dumps do not include Blob objects.

A disposable private-Blob recovery verification workflow has been added. It writes a synthetic canary object, reads it back, encrypts a backup with AES-256, transfers the encrypted artifact between GitHub Actions jobs, restores it to a separate private object path, verifies the SHA-256 checksum and deletes the canary objects. This workflow is not yet verified until a manual run passes. It is not a substitute for an inventory-backed backup of all production datasets and model artifacts. The last observed Blob inventory was empty.

## 6. Machine-learning boundary

The research pipeline validates labelled CSV data, applies documented feature decisions, trains candidate models, evaluates held-out records and stores metrics and explanations. The supported worker model version is explicitly versioned. SHAP output is bounded to avoid unbounded request-time work.

Benchmark experiments are exploratory. CICIDS2017 Friday DDoS and UNSW-NB15 results are recorded separately; neither proves generalisation to current live networks. The UNSW-NB15 external-test false-positive rate exceeded the validation-selected cap, and the CICIDS2017 result is limited to one DDoS scenario. Capture-, session-, host- and time-level independence still requires further review.

## 7. Security and reliability

- Enforce permissions in Django, not only in the UI.
- Validate file size, type, CSV structure and provenance; never execute uploaded files.
- Keep secrets in encrypted environment/secret stores.
- Restrict CORS, hosts and CSRF trusted origins.
- Use HTTPS, secure cookies and safe error responses.
- Avoid public Blob URLs and enforce owner checks on file access.
- Use bounded worker batches, checksums and audit records.
- Maintain separate encrypted database and object-storage recovery procedures.

See [Security and privacy](SECURITY_AND_PRIVACY.md), [Backup and restore](BACKUP_AND_RESTORE.md) and [Submission readiness](SUBMISSION_READINESS.md).

## 8. Deployment

The project is linked to Vercel and uses Vercel Python serverless functions for Django, Vercel static hosting for React, Neon PostgreSQL and private Vercel Blob. Railway is not part of the current deployment.

On 10 December 2026, the repository's `main` branch advanced to `cbfa936229f37141d5aadceb4e7b080840f0c0b1`. The latest recorded full CI run for that commit passed backend security/dependency checks, Django API tests, ML data-validation tests, and the React production build. The existing Vercel Production deployment is behind this commit. A deployment attempt for the newer revision was rejected because the account had reached its daily deployment quota. Do not assume the latest repository changes—including registered-sensor telemetry ingestion—are present in production until a new deployment reports READY and its deployed commit is checked. The repository's configured homepage alias is `https://sentinelai-ruddy-pi.vercel.app`.

Vercel SSO protection is enabled on default deployment domains except custom domains. Confirm access requirements before sharing the default production URL with external evaluators.
